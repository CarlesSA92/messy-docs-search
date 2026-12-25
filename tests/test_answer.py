import pytest

from answer import SENTINEL, answer
from ingest import ingest
from search import SearchIndex
from tests.test_search import fake_embed

QUESTION = "¿Cuánto cuesta el metro cúbico al mes en Zaragoza?"


@pytest.fixture(scope="module")
def index():
    return SearchIndex(ingest(), embed_fn=fake_embed, use_cache=False)


def must_not_be_called(system, user):
    raise AssertionError("no debería llamar al modelo")


def test_below_the_floor_it_says_no_without_calling_the_model(index):
    result = answer(QUESTION, "comercial", index, must_not_be_called, floor=1.01)
    assert result["status"] == "no_answer" and result["reason"] == "below_floor"


def test_the_model_can_say_it_does_not_know(index):
    result = answer(QUESTION, "comercial", index, lambda s, u: SENTINEL, floor=0)
    assert result["status"] == "no_answer" and result["reason"] == "model_said_no"


def test_a_citation_to_a_chunk_it_was_not_given_is_not_accepted(index):
    result = answer(QUESTION, "comercial", index, lambda s, u: "Cuesta 99 EUR [inventado#7].", floor=0)
    assert result["status"] == "no_answer" and result["reason"] == "no_valid_citation"


def test_a_supported_answer_keeps_its_sources(index):
    def llm(system, user):
        assert "[storage-rates#4]" in user  # el chunk correcto está en el contexto
        return "En Zaragoza son 16 EUR por metro cúbico al mes [storage-rates#4]."
    result = answer(QUESTION, "comercial", index, llm, floor=0)
    assert result["status"] == "answered" and result["sources"] == ["storage-rates#4"]


def test_a_role_never_gets_forbidden_chunks_in_the_prompt(index):
    def llm(system, user):
        assert "storage-rates" not in user and "boletin" not in user
        return SENTINEL
    answer(QUESTION, "soporte", index, llm, floor=0)


def test_an_empty_model_output_is_a_no_answer_not_a_crash(index):
    result = answer(QUESTION, "comercial", index, lambda s, u: "", floor=0)
    assert result["status"] == "no_answer" and result["reason"] == "empty_output"