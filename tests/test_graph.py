import pytest

from app.config import get_settings
from app.service import build_service


@pytest.fixture(scope="module")
def service():
    return build_service(get_settings())


def test_in_scope_question_is_grounded_with_citation(service):
    result = service.ask("How long does my password need to be?")
    assert result["grounded"] is True
    assert "14 characters" in result["answer"]
    assert result["sources"] and result["sources"][0]["source"] == "it_security.md"


def test_out_of_scope_question_abstains_after_rewrites(service):
    result = service.ask("What is the capital of France?")
    assert result["grounded"] is False
    assert result["sources"] == []
    assert sum(step.startswith("rewrite") for step in result["trace"]) == service.settings.max_rewrites
