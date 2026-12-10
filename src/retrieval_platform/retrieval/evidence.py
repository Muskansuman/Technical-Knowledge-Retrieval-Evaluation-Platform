"""Evidence packaging: every result carries enough provenance to locate and audit it."""
from __future__ import annotations


def package(chunk: dict, doc: dict, rank: int, score: float, method: str, reranked: bool) -> dict | None:
    """Return a result dict, or None if provenance cannot be established (never return unsourced text)."""
    if not chunk.get("source_uri") or not doc or not chunk.get("chunk_id"):
        return None
    return {
        "rank": rank,
        "chunk_id": chunk["chunk_id"],
        "document_id": chunk["document_id"],
        "title": doc.get("title"),
        "section": " / ".join(chunk["section_path"]),
        "section_path": chunk["section_path"],
        "section_key": chunk["section_key"],
        "section_keys": chunk.get("section_keys") or [chunk["section_key"]],
        "page": chunk.get("page_number"),
        "char_start": chunk["char_start"],
        "char_end": chunk["char_end"],
        "text": chunk["text"],
        "source_uri": chunk["source_uri"],
        "product": chunk.get("product"),
        "document_version": chunk.get("version"),
        "document_updated_at": doc.get("updated_at"),
        "index_generation": chunk.get("generation"),
        "score": round(float(score), 6),
        "retrieval_method": method,
        "reranked": reranked,
    }
