import json

import pytest

from config import ROOT
from eval import evaluate, first_hit, precision_at_k, recall_at_k, reciprocal_rank
from ingest import ingest
from search import SearchIndex
from tests.test_search import fake_embed

FOUND = ["x", "a", "y", "b", "z", "c"]


def test_recall_counts_the_share_of_expected_chunks_in_the_top_k():
    assert recall_at_k(FOUND, ["a", "b"], k=5) == 1.0
    assert recall_at_k(FOUND, ["a", "c"], k=5) == 0.5  # "c" está en la posición 6


def test_precision_divides_by_k():
    assert precision_at_k(FOUND, ["a", "b"], k=5) == pytest.approx(2 / 5)


def test_reciprocal_rank_uses_the_first_hit_only():
    assert reciprocal_rank(FOUND, ["b", "a"], k=5) == 0.5  # "a" está en la posición 2
    assert reciprocal_rank(FOUND, ["c"], k=5) == 0.0


def test_first_hit_looks_at_the_whole_list():
    assert first_hit(FOUND, ["c"]) == 6
    assert first_hit(FOUND, ["nada"]) is None


def test_full_evaluation_runs_and_leaks_nothing():
    questions = json.loads((ROOT / "eval_set.json").read_text(encoding="utf-8"))
    report = evaluate(SearchIndex(ingest(), embed_fn=fake_embed, use_cache=False), questions)
    assert report["permission_leaks"] == 0
    assert report["answerable_questions"] == 22
    assert set(report["overall"]) == {"bm25", "dense", "hybrid"}