"""Paso 4: búsqueda por palabras clave (BM25), por significado (embeddings) y fusión RRF."""
import hashlib
import json
import os
import re
import sys
import unicodedata
from typing import Callable

import numpy as np
from rank_bm25 import BM25Okapi

from config import CHUNKS_PATH, ROOT, RRF_K, TOP_K

EMBED_CACHE = ROOT / "results" / "embeddings.json"
CANDIDATES = 20  # cuántos resultados de cada método entran en la fusión

# Palabras tan frecuentes que no ayudan a distinguir un chunk de otro.
STOPWORDS = set("""
a al con de del el en es la las lo los o para por que se su sus un una y
como cual cuanto cuando donde quien qué cuál cuánto cómo quién
""".split())


def tokenize(text: str) -> list[str]:
    """Minúsculas, sin acentos, solo letras y números, sin stopwords."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return [t for t in re.findall(r"[a-z0-9]+", text) if t not in STOPWORDS]


def load_chunks() -> list[dict]:
    with CHUNKS_PATH.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]


# ---------- Embeddings, con caché para no pagar dos veces el mismo texto ----------

def openai_embed(texts: list[str]) -> list[list[float]]:
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv()
    client = OpenAI(api_key=os.environ["LLM_API_KEY"], base_url=os.environ["LLM_BASE_URL"])
    response = client.embeddings.create(model=os.environ["EMBEDDING_MODEL"], input=texts)
    return [item.embedding for item in response.data]


def cached_embed(texts: list[str], embed_fn: Callable) -> np.ndarray:
    cache = json.loads(EMBED_CACHE.read_text(encoding="utf-8")) if EMBED_CACHE.exists() else {}
    model = os.environ.get("EMBEDDING_MODEL", "")
    keys = [hashlib.sha256((model + t).encode("utf-8")).hexdigest() for t in texts]
    missing = [t for t, k in zip(texts, keys) if k not in cache]
    if missing:
        for t, vector in zip(missing, embed_fn(missing)):
            cache[hashlib.sha256((model + t).encode("utf-8")).hexdigest()] = vector
        EMBED_CACHE.parent.mkdir(parents=True, exist_ok=True)
        EMBED_CACHE.write_text(json.dumps(cache), encoding="utf-8")
    return np.array([cache[k] for k in keys], dtype=float)


def normalize(m: np.ndarray) -> np.ndarray:
    return m / np.linalg.norm(m, axis=-1, keepdims=True)


# ---------- El índice ----------

class SearchIndex:
    def __init__(self, chunks: list[dict], embed_fn: Callable = openai_embed, use_cache: bool = True):
        self.chunks = chunks
        self.ids = [c["chunk_id"] for c in chunks]
        self.bm25 = BM25Okapi([tokenize(c["section"] + " " + c["text"]) for c in chunks])
        self._embed = (lambda t: cached_embed(t, embed_fn)) if use_cache else (lambda t: np.array(embed_fn(t), dtype=float))
        self.vectors = normalize(self._embed([c["text"] for c in chunks]))

    def _visible(self, role: str) -> np.ndarray:
        """Máscara de los chunks que este rol puede ver. Se aplica ANTES de ordenar."""
        return np.array([role in c["allowed_roles"] for c in self.chunks])

    def _rank(self, scores: np.ndarray, role: str, k: int) -> list[tuple[str, float]]:
        scores = np.where(self._visible(role), scores, -np.inf)
        order = [i for i in np.argsort(-scores) if np.isfinite(scores[i])]
        return [(self.ids[i], float(scores[i])) for i in order[:k]]

    def bm25_search(self, query: str, role: str, k: int = TOP_K):
        scores = self.bm25.get_scores(tokenize(query))
        # Un chunk sin ninguna palabra de la pregunta no es un resultado de BM25:
        # si lo dejáramos, entraría en la fusión en una posición arbitraria y sumaría votos.
        scores = np.where(scores > 0, scores, -np.inf)
        return self._rank(scores, role, k)

    def dense_search(self, query: str, role: str, k: int = TOP_K):
        q = normalize(self._embed([query]))[0]
        return self._rank(self.vectors @ q, role, k)  # coseno: vectores ya normalizados

    def hybrid_search(self, query: str, role: str, k: int = TOP_K):
        lists = [
            [cid for cid, _ in self.bm25_search(query, role, CANDIDATES)],
            [cid for cid, _ in self.dense_search(query, role, CANDIDATES)],
        ]
        return rrf(lists)[:k]


def rrf(rankings: list[list[str]], k: int = RRF_K) -> list[tuple[str, float]]:
    """Reciprocal Rank Fusion: cada lista suma 1 / (k + posición). Usa posiciones,
    no puntuaciones, porque BM25 y el coseno tienen escalas distintas."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for position, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (k + position)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)


if __name__ == "__main__":
    # Uso: uv run python search.py "tu pregunta" [rol]
    query = sys.argv[1]
    role = sys.argv[2] if len(sys.argv) > 2 else "comercial"
    index = SearchIndex(load_chunks())
    for name, results in [
        ("BM25", index.bm25_search(query, role)),
        ("Densa", index.dense_search(query, role)),
        ("Híbrida", index.hybrid_search(query, role)),
    ]:
        print(f"\n{name}")
        for chunk_id, score in results:
            print(f"  {score:8.4f}  {chunk_id}")