import pytest

from app.config import get_settings
from app.service import build_retriever


@pytest.fixture(scope="module")
def retriever():
    return build_retriever(get_settings())


@pytest.mark.parametrize(
    "question,source",
    [
        ("How long does my password need to be?", "it_security.md"),
        ("What is the hotel spending limit in big cities?", "expense_policy.md"),
        ("What hours do I have to be online when working from home?", "remote_work.md"),
        ("How many days of annual leave do I get?", "leave_policy.md"),
    ],
)
def test_hybrid_returns_right_document(retriever, question, source):
    hits = retriever.search(question, k=3, mode="hybrid")
    assert source in [h.chunk.source for h in hits[:2]]


def test_all_modes_work(retriever):
    for mode in retriever.MODES:
        assert retriever.search("sick leave certificate", k=3, mode=mode)


def test_invalid_mode_raises(retriever):
    with pytest.raises(ValueError):
        retriever.search("x", mode="nope")
