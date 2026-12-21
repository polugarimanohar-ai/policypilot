"""Hybrid retrieval: dense vectors + BM25, fused with Reciprocal Rank Fusion (RRF)."""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from rank_bm25 import BM25Okapi

from .ingest import Chunk

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "to", "of", "and", "or", "in", "on", "at",
    "for", "do", "does", "did", "i", "my", "me", "we", "our", "you", "your", "it", "its", "can",
    "what", "which", "who", "whom", "how", "when", "where", "why", "should", "would", "could",
    "get", "with", "that", "this", "if", "by", "from", "as", "there", "have", "has", "need",
}


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9$]+", text.lower()) if t not in STOPWORDS]


@dataclass
class Hit:
    chunk: Chunk
    score: float


class HybridRetriever:
    MODES = ("dense", "sparse", "hybrid")

    def __init__(self, chunks: list[Chunk], embedder) -> None:
        if not chunks:
            raise ValueError("No chunks to index. Add documents to the docs directory.")
        self.chunks = chunks
        self.embedder = embedder
        self.matrix = embedder.embed_documents([c.search_text for c in chunks])
        self.bm25 = BM25Okapi([tokenize(c.search_text) for c in chunks])

    # --- individual rankers -------------------------------------------------
    def _dense(self, query: str, k: int) -> list[tuple[int, float]]:
        sims = self.matrix @ self.embedder.embed_query(query)
        order = np.argsort(-sims)[:k]
        return [(int(i), float(sims[i])) for i in order]

    def _sparse(self, query: str, k: int) -> list[tuple[int, float]]:
        scores = self.bm25.get_scores(tokenize(query))
        order = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in order if scores[i] > 0]

    # --- public API -----------------------------------------------------------
    def search(self, query: str, k: int = 4, mode: str = "hybrid", rrf_k: int = 60) -> list[Hit]:
        if mode not in self.MODES:
            raise ValueError(f"mode must be one of {self.MODES}")
        pool = max(k * 3, 10)
        if mode == "dense":
            ranked = self._dense(query, k)
        elif mode == "sparse":
            ranked = self._sparse(query, k)
        else:
            fused: dict[int, float] = {}
            for ranking in (self._dense(query, pool), self._sparse(query, pool)):
                for rank, (idx, _) in enumerate(ranking):
                    fused[idx] = fused.get(idx, 0.0) + 1.0 / (rrf_k + rank + 1)
            ranked = sorted(fused.items(), key=lambda kv: -kv[1])[:k]
        return [Hit(chunk=self.chunks[i], score=s) for i, s in ranked]
