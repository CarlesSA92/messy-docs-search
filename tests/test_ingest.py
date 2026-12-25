from config import CORPUS_DIR
from ingest import fix_two_columns, ingest, split_table

REQUIRED = {"chunk_id", "source", "doc_type", "section", "allowed_roles", "version", "updated_at", "text"}


def test_every_chunk_has_all_labels_and_a_unique_id(): 
    chunks = ingest()
    assert all(REQUIRED <= chunk.keys() for chunk in chunks)
    ids = [c["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids))


def test_table_rows_keep_their_headers(): 
    rows = split_table("almacen,tarifa_m3_mes\nZaragoza,16\n", "storage-rates")
    assert rows == [("fila 1", "Tabla storage-rates · almacen: Zaragoza · tarifa_m3_mes: 16")]


def test_two_columns_are_not_mixed(): 
    text = (CORPUS_DIR / "boletin-semana-34.txt").read_text(encoding="utf-8")
    fixed = fix_two_columns(text)
    # Leído línea a línea, estas dos frases aparecen juntas; tras corregir, no.
    assert "con sede\nen Los Ángeles" in fixed
    assert "con sede      Excepciones" not in fixed
    assert fixed.index("Maya Chen") < fixed.index("Carlos Vega")


def test_pricing_is_only_visible_to_sales(): 
    chunks = ingest()
    rates = [c for c in chunks if c["source"] == "storage-rates.csv"]
    assert len(rates) == 6
    assert all(c["allowed_roles"] == ["comercial"] for c in rates)