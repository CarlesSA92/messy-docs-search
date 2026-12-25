import zlib

import numpy as np
import pytest

from ingest import ingest
from search import SearchIndex, rrf, tokenize


def fake_embed(texts):
    """Embedding falso para los tests: trigramas de letras repartidos en 256 casillas.
    No entiende significados, pero es determinista y no llama a ninguna API."""
    vectors = []
    for text in texts:
        v = np.zeros(256)
        t = " ".join(tokenize(text))
        for i in range(len(t) - 2):
            v[zlib.crc32(t[i:i + 3].encode()) % 256] += 1
        vectors.append(v + 1e-9)
    return vectors


@pytest.fixture(scope="module")
def index():
    return SearchIndex(ingest(), embed_fn=fake_embed, use_cache=False)


def test_tokenize_ignores_accents_case_and_stopwords():
    assert tokenize("¿Quién es Sofía Ramos?") == ["sofia", "ramos"]


def test_rrf_rewards_appearing_in_both_lists():
    fused = dict(rrf([["a", "b"], ["b", "c"]]))
    assert fused["b"] == pytest.approx(1 / 62 + 1 / 61)
    assert fused["b"] > fused["a"] > fused["c"]


def test_rrf_keeps_documents_found_by_only_one_method():
    assert {cid for cid, _ in rrf([["a"], ["c"]])} == {"a", "c"}


def test_bm25_finds_an_exact_name(index):
    assert index.bm25_search("¿Qué zonas cubre SEUR?", "soporte")[0][0] == "carrier-coverage#1"


def test_a_role_never_sees_chunks_it_is_not_allowed_to(index):
    question = "¿Cuánto cuesta el metro cúbico al mes en Zaragoza?"
    for search in (index.bm25_search, index.dense_search, index.hybrid_search):
        found = [cid for cid, _ in search(question, "soporte", 28)]
        assert not any(cid.startswith(("storage-rates", "storage-pricing", "boletin")) for cid in found)


def test_the_allowed_role_does_find_the_table_row(index):
    found = [cid for cid, _ in index.hybrid_search("¿Cuánto cuesta el metro cúbico al mes en Zaragoza?", "comercial")]
    assert "storage-rates#4" in found


def test_bm25_returns_nothing_when_no_word_matches(index):
    assert index.bm25_search("xilófono", "comercial") == []