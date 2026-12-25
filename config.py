"""Parámetros del proyecto en un solo sitio."""
from pathlib import Path

ROOT = Path(__file__).parent
CORPUS_DIR = ROOT / "corpus"
CHUNKS_PATH = ROOT / "results" / "chunks.jsonl"

# Búsqueda (se usan a partir del paso 4)
TOP_K = 5        # cuántos resultados evaluamos (Recall@5, Precision@5)
RRF_K = 60       # constante de RRF: 1 / (60 + posición)

# Respuesta (paso 7)
ANSWER_METHOD = "dense"  # el que mejor midió en el paso 6 (MRR 0,924 frente a 0,894 de la híbrida)
NO_ANSWER_FLOOR = 0.30   # por debajo, "no lo sé" sin llamar al modelo. Está por debajo de
                         # todas las preguntas con respuesta (la más baja, q05, saca 0,364):
                         # solo filtra lo claramente fuera de tema. El resto lo decide el modelo.

# Ingesta
COLUMN_SPLIT = 50  # en el boletín, la columna derecha empieza en el carácter 50

# Quién puede ver cada documento. Lo que no aparece aquí lo ven todos los roles.
ALL_ROLES = ["soporte", "comercial"]
ALLOWED_ROLES = {
    "storage-pricing": ["comercial"],
    "storage-rates": ["comercial"],
    "boletin-semana-34": ["comercial"],
}