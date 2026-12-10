"""Chroma-backed vector store. Stores embeddings + filterable metadata only
(no passage text), so deleting a document's vectors removes every derived copy
of its content from this store."""
from __future__ import annotations

from pathlib import Path

import chromadb
import numpy as np

FILTER_FIELDS = ("product", "version", "document_type", "document_id")


def to_chroma_where(filters: dict | None) -> dict | None:
    """Translate {'product': 'x', 'version': ['1.2','2.0']} into a Chroma where clause.
    Must stay consistent with retrieval.filters.matches()."""
    if not filters:
        return None
    clauses = []
    for k, v in filters.items():
        if k not in FILTER_FIELDS or v in (None, "", []):
            continue
        clauses.append({k: {"$in": list(v)}} if isinstance(v, (list, tuple, set)) else {k: {"$eq": v}})
    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}


class ChromaVectorStore:
    def __init__(self, path: Path | None, collection: str):
        if path is None:
            self.client = chromadb.EphemeralClient()
        else:
            path.mkdir(parents=True, exist_ok=True)
            self.client = chromadb.PersistentClient(path=str(path))
        self.collection_name = collection
        self.col = self.client.get_or_create_collection(collection, embedding_function=None,
                                                        metadata={"hnsw:space": "cosine"})

    def reset(self) -> None:
        self.client.delete_collection(self.collection_name)
        self.col = self.client.get_or_create_collection(self.collection_name, embedding_function=None,
                                                        metadata={"hnsw:space": "cosine"})

    def add(self, ids: list[str], vectors: np.ndarray, metadatas: list[dict]) -> None:
        if ids:
            self.col.upsert(ids=ids, embeddings=vectors.tolist(), metadatas=metadatas)

    def delete(self, ids: list[str]) -> None:
        if ids:
            self.col.delete(ids=ids)

    def count(self) -> int:
        return self.col.count()

    def all_ids(self) -> list[str]:
        return self.col.get(include=[])["ids"]

    def query(self, vector: np.ndarray, n: int, filters: dict | None = None) -> list[tuple[str, float]]:
        total = self.col.count()
        if total == 0:
            return []
        res = self.col.query(query_embeddings=[vector.tolist()], n_results=min(n, total),
                             where=to_chroma_where(filters), include=["distances"])
        # cosine distance -> similarity
        return [(i, 1.0 - float(d)) for i, d in zip(res["ids"][0], res["distances"][0])]
