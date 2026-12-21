"""Wires ingestion, retrieval, LLM and the agent graph into one object."""
from __future__ import annotations

from dataclasses import dataclass

from .config import Settings, get_settings
from .embeddings import get_embedder
from .graph import build_graph
from .ingest import build_chunks, load_documents
from .llm import get_llm
from .retrieval import HybridRetriever


@dataclass
class Service:
    settings: Settings
    retriever: HybridRetriever
    graph: object

    def ask(self, question: str) -> dict:
        state = self.graph.invoke({"question": question, "attempts": 0, "trace": []})
        sources = [
            {
                "id": i,
                "source": hit.chunk.source,
                "section": hit.chunk.section,
                "snippet": hit.chunk.text,
            }
            for i, hit in enumerate(state.get("docs", []), 1)
        ]
        return {
            "answer": state["answer"],
            "grounded": state["grounded"],
            "sources": sources if state["grounded"] else [],
            "trace": state["trace"],
        }


def build_retriever(settings: Settings) -> HybridRetriever:
    docs = load_documents(settings.docs_dir)
    chunks = build_chunks(docs, settings.chunk_chars, settings.chunk_overlap)
    return HybridRetriever(chunks, get_embedder(settings.embedding_backend, settings.sbert_model))


def build_service(settings: Settings | None = None) -> Service:
    settings = settings or get_settings()
    retriever = build_retriever(settings)
    graph = build_graph(retriever, get_llm(settings), settings.top_k, settings.max_rewrites)
    return Service(settings, retriever, graph)
