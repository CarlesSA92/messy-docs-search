import shutil

from config import CORPUS_DIR
from ingest import chunk_file, replace_source


def test_an_updated_file_replaces_all_its_old_chunks(tmp_path):
    shutil.copy(CORPUS_DIR / "storage-rates.csv", tmp_path)
    path = tmp_path / "storage-rates.csv"
    other = chunk_file(CORPUS_DIR / "sla-delivery.md")
    chunks = other + chunk_file(path)
    old_version = chunks[-1]["version"]

    path.write_text(path.read_text(encoding="utf-8").replace(",16,", ",17,"), encoding="utf-8")
    updated = replace_source(chunks, path)

    rates = [c for c in updated if c["source"] == "storage-rates.csv"]
    assert len(rates) == 6
    assert all(c["version"] != old_version for c in rates)
    assert not any("tarifa_m3_mes: 16 " in c["text"] for c in rates)
    assert any("tarifa_m3_mes: 17 " in c["text"] for c in rates)
    assert [c for c in updated if c["source"] == "sla-delivery.md"] == other  # los demás no cambian


def test_a_deleted_file_loses_all_its_chunks(tmp_path):
    shutil.copy(CORPUS_DIR / "storage-rates.csv", tmp_path)
    path = tmp_path / "storage-rates.csv"
    chunks = chunk_file(path)
    path.unlink()
    assert replace_source(chunks, path) == []