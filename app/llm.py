"""LLM abstraction used by the agent: grade, rewrite and answer.

Providers: Anthropic, OpenAI-compatible (OpenAI, Groq, Ollama via OPENAI_BASE_URL) and an
offline `mock` provider that answers extractively so the whole project runs without an API key.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod

from .config import Settings
from .retrieval import Hit, tokenize

GRADE_SYSTEM = (
    "You are a strict relevance grader for a retrieval system. Decide whether the passages "
    "contain enough information to answer the question. Reply with exactly YES or NO."
)
REWRITE_SYSTEM = (
    "You rewrite search queries. Given a user question and a query that failed to retrieve "
    "useful passages, produce a better keyword-rich query using likely wording from company "
    "policy documents. Reply with the new query only."
)
ANSWER_SYSTEM = (
    "You are PolicyPilot, an assistant that answers questions using ONLY the numbered passages "
    "provided. Be concise and precise. Cite passages inline like [1] or [2]. If the passages "
    "do not contain the answer, say you could not find it. Never invent facts."
)


def format_passages(hits: list[Hit]) -> str:
    return "\n\n".join(
        f"[{i}] (source: {h.chunk.source} > {h.chunk.section})\n{h.chunk.text}" for i, h in enumerate(hits, 1)
    )


class LLM(ABC):
    @abstractmethod
    def _complete(self, system: str, user: str, max_tokens: int = 500) -> str: ...

    def grade(self, question: str, hits: list[Hit]) -> bool:
        out = self._complete(
            GRADE_SYSTEM,
            f"Question: {question}\n\nPassages:\n{format_passages(hits)}\n\nAnswer YES or NO.",
            max_tokens=5,
        )
        return out.strip().upper().startswith("YES")

    def rewrite(self, question: str, previous_query: str) -> str:
        out = self._complete(
            REWRITE_SYSTEM, f"Question: {question}\nFailed query: {previous_query}", max_tokens=60
        )
        return out.strip().strip('"') or question

    def answer(self, question: str, hits: list[Hit]) -> str:
        return self._complete(
            ANSWER_SYSTEM, f"Passages:\n{format_passages(hits)}\n\nQuestion: {question}", max_tokens=400
        ).strip()


class AnthropicLLM(LLM):
    def __init__(self, model: str) -> None:
        import anthropic

        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.model = model

    def _complete(self, system: str, user: str, max_tokens: int = 500) -> str:
        msg = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(block.text for block in msg.content if block.type == "text")


class OpenAILLM(LLM):
    def __init__(self, model: str) -> None:
        from openai import OpenAI

        self.client = OpenAI()  # reads OPENAI_API_KEY / OPENAI_BASE_URL
        self.model = model

    def _complete(self, system: str, user: str, max_tokens: int = 500) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=0,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        )
        return resp.choices[0].message.content or ""


def _stem(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


class MockLLM(LLM):
    """Deterministic, offline stand-in. Answers by returning the best-matching sentence."""

    def _complete(self, system: str, user: str, max_tokens: int = 500) -> str:  # pragma: no cover
        return ""

    def _terms(self, text: str) -> set[str]:
        return {_stem(t) for t in tokenize(text) if len(t) > 2}

    def grade(self, question: str, hits: list[Hit]) -> bool:
        q = self._terms(question)
        if not q or not hits:
            return False
        passage_terms = set().union(*(self._terms(h.chunk.search_text) for h in hits))
        return len(q & passage_terms) / len(q) >= 0.6

    def rewrite(self, question: str, previous_query: str) -> str:
        return " ".join(sorted(self._terms(question)))

    def answer(self, question: str, hits: list[Hit]) -> str:
        q = self._terms(question)
        best, best_score = "", -1.0
        for n, hit in enumerate(hits, 1):
            for sentence in re.split(r"(?<=[.!?])\s+", hit.chunk.text):
                score = len(q & self._terms(sentence)) / (1 + 0.01 * len(sentence))
                if score > best_score:
                    best, best_score = f"{sentence.strip()} [{n}]", score
        return best


def get_llm(settings: Settings) -> LLM:
    if settings.llm_provider == "anthropic":
        return AnthropicLLM(settings.llm_model)
    if settings.llm_provider == "openai":
        return OpenAILLM(settings.llm_model)
    if settings.llm_provider == "mock":
        return MockLLM()
    raise ValueError(f"Unknown LLM_PROVIDER '{settings.llm_provider}'")
