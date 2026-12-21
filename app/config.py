"""Central configuration. Everything is driven by environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    docs_dir: Path
    embedding_backend: str  # "sbert" (semantic) or "tfidf" (offline, no model download)
    sbert_model: str
    llm_provider: str  # "anthropic" | "openai" | "mock"
    llm_model: str
    top_k: int
    max_rewrites: int
    chunk_chars: int
    chunk_overlap: int


def _detect_provider() -> str:
    explicit = os.getenv("LLM_PROVIDER", "").strip().lower()
    if explicit:
        return explicit
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return "mock"  # offline extractive mode: no API key needed


def get_settings() -> Settings:
    provider = _detect_provider()
    default_model = {"anthropic": "claude-haiku-5-5", "openai": "gpt-4o-mini"}.get(provider, "mock")
    return Settings(
        docs_dir=Path(os.getenv("DOCS_DIR", ROOT / "data" / "docs")),
        embedding_backend=os.getenv("EMBEDDING_BACKEND", "sbert").lower(),
        sbert_model=os.getenv("SBERT_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
        llm_provider=provider,
        llm_model=os.getenv("LLM_MODEL", default_model),
        top_k=int(os.getenv("TOP_K", "4")),
        max_rewrites=int(os.getenv("MAX_REWRITES", "2")),
        chunk_chars=int(os.getenv("CHUNK_CHARS", "700")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "100")),
    )
