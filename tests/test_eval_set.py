import json

from config import ROOT
from ingest import ingest

EVAL = json.loads((ROOT / "eval_set.json").read_text(encoding="utf-8"))
CHUNKS = {c["chunk_id"]: c for c in ingest()}


def test_ids_are_unique_and_there_are_at_least_20_questions():
    ids = [q["id"] for q in EVAL]
    assert len(ids) == len(set(ids)) >= 20


def test_every_expected_chunk_exists():
    for q in EVAL:
        for chunk_id in q["expected"]:
            assert chunk_id in CHUNKS, f"{q['id']}: {chunk_id} no existe"


def test_the_role_can_see_every_expected_chunk():
    for q in EVAL:
        for chunk_id in q["expected"]:
            assert q["role"] in CHUNKS[chunk_id]["allowed_roles"], f"{q['id']}: {q['role']} no puede ver {chunk_id}"


def test_no_answer_questions_expect_nothing():
    for q in EVAL:
        if q["kind"] in {"no_answer", "acl"}:
            assert q["expected"] == []
        else:
            assert q["expected"], f"{q['id']} necesita al menos un chunk esperado"