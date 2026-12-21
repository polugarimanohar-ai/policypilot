"""Pluggable embedding backends.

sbert : semantic embeddings (best quality, downloads a small model on first use)
tfidf : lexical vectors, fully offline. Used for tests/CI and as a baseline.
"""
from __future__ import annotations

import numpy as np


class TfidfEmbedder:
    name = "tfidf"

    def __init__(self) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        from sklearn.preprocessing import normalize

        return normalize(self.vectorizer.fit_transform(texts)).toarray()

    def embed_query(self, text: str) -> np.ndarray:
        from sklearn.preprocessing import normalize

        return normalize(self.vectorizer.transform([text])).toarray()[0]


class SbertEmbedder:
    name = "sbert"

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer  # lazy: heavy import

        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self.model.encode(texts, normalize_embeddings=True))

    def embed_query(self, text: str) -> np.ndarray:
        return np.asarray(self.model.encode([text], normalize_embeddings=True)[0])


def get_embedder(backend: str, sbert_model: str):
    if backend == "tfidf":
        return TfidfEmbedder()
    if backend == "sbert":
        return SbertEmbedder(sbert_model)
    raise ValueError(f"Unknown EMBEDDING_BACKEND '{backend}' (use 'sbert' or 'tfidf')")
