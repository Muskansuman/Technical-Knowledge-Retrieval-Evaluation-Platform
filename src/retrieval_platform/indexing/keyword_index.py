"""BM25 keyword index (rank-bm25) over active chunks.

rank-bm25 has no incremental API, so the index is rebuilt from the active
chunk snapshot whenever the index manager marks it dirty. For this corpus a
rebuild takes milliseconds; a larger deployment would swap this class for a
search engine (OpenSearch/Elasticsearch/Tantivy) behind the same interface.
"""
from __future__ import annotations

import threading

import numpy as np
from rank_bm25 import BM25Okapi

from ..common.text import tokenize


class BM25Index:
    def __init__(self, k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        self._lock = threading.Lock()
        self._snapshot: tuple[list[dict], BM25Okapi | None] = ([], None)

    def rebuild(self, chunks: list[dict]) -> None:
        docs = [tokenize(c["index_text"]) for c in chunks]
        bm25 = BM25Okapi(docs, k1=self.k1, b=self.b) if docs else None
        with self._lock:
            self._snapshot = (chunks, bm25)  # atomic swap

    def __len__(self) -> int:
        return len(self._snapshot[0])

    def vector_ids(self) -> list[str]:
        return [c["vector_id"] for c in self._snapshot[0]]

    def search(self, query: str, n: int, mask_fn=None) -> list[tuple[str, float]]:
        chunks, bm25 = self._snapshot
        if bm25 is None:
            return []
        q = tokenize(query)
        if not q:
            return []
        scores = bm25.get_scores(q)
        if mask_fn is not None:
            mask = np.array([mask_fn(c) for c in chunks], dtype=bool)
            scores = np.where(mask, scores, -np.inf)
        order = np.argsort(-scores, kind="stable")[:n]
        return [(chunks[i]["vector_id"], float(scores[i])) for i in order if scores[i] > 0 and np.isfinite(scores[i])]

    def score_texts(self, query: str, vector_ids: list[str]) -> dict[str, float]:
        """BM25 scores (corpus statistics from the full index) for specific chunks."""
        chunks, bm25 = self._snapshot
        if bm25 is None:
            return {}
        pos = {c["vector_id"]: i for i, c in enumerate(chunks)}
        idx = [pos[v] for v in vector_ids if v in pos]
        if not idx:
            return {}
        s = bm25.get_batch_scores(tokenize(query), idx)
        return {chunks[i]["vector_id"]: float(x) for i, x in zip(idx, s)}
