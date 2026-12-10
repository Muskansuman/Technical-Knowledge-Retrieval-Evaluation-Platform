"""Lexical (BM25) candidate retrieval with the same metadata filters as vector search."""
from __future__ import annotations

from ..indexing.index_manager import IndexManager
from .filters import matches


def keyword_search(index: IndexManager, query: str, n: int, filters: dict | None) -> list[tuple[str, float]]:
    mask = (lambda c: matches(c, filters)) if filters else None
    return index.bm25.search(query, n, mask)
