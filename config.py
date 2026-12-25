"""Parámetros del proyecto en un solo sitio."""
from pathlib import Path

ROOT = Path(__file__).parent
CORPUS_DIR = ROOT / "corpus"
CHUNKS_PATH = ROOT / "results" / "chunks.jsonl"

# Búsqueda (se usan a partir del paso 4)
TOP_K = 5        # cuántos resultados evaluamos (Recall@5, Precision@5)
RRF_K = 60       # constante de RRF: 1 / (60 + posición)
MIN_SCORE = 0.35 # umbral de "no lo sé" (coseno de la búsqueda densa)

# Ingesta
COLUMN_SPLIT = 50  # en el boletín, la columna derecha empieza en el carácter 50

# Quién puede ver cada documento. Lo que no aparece aquí lo ven todos los roles.
ALL_ROLES = ["soporte", "comercial"]
ALLOWED_ROLES = {
    "storage-pricing": ["comercial"],
    "storage-rates": ["comercial"],
    "boletin-semana-34": ["comercial"],
}