"""Semantic (dense vector) candidate retrieval."""
from __future__ import annotations

import numpy as np

from ..indexing.index_manager import IndexManager


def embed_query(index: IndexManager, query: str) -> np.ndarray:
    return index.encoder.encode([query])[0]


def semantic_search(index: IndexManager, qvec: np.ndarray, n: int, filters: dict | None) -> list[tuple[str, float]]:
    return index.vectors.query(qvec, n, filters)
