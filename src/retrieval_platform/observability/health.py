"""Index freshness and readiness checks."""
from __future__ import annotations

from datetime import datetime, timezone

from ..common.text import sha256_bytes
from ..indexing.index_manager import IndexManager
from ..ingestion.connectors.local import LocalManifestConnector
from .metrics import REGISTRY


def freshness(index: IndexManager, connector: LocalManifestConnector) -> dict:
    """Compare approved sources with what is indexed.

    stale    - source content hash differs from the indexed hash (needs re-index)
    missing  - approved source not indexed
    removed  - indexed document no longer in the approved source list (needs deletion)
    """
    sources, _ = connector.discover()
    indexed = {d["document_id"]: d for d in index.store.documents("active")}
    stale, missing = [], []
    for s in sources:
        d = indexed.get(s.document_id)
        if d is None:
            missing.append(s.document_id)
            continue
        try:
            if sha256_bytes(connector.read(s)) != d["content_hash"]:
                stale.append(s.document_id)
        except OSError:
            stale.append(s.document_id)
    removed = sorted(set(indexed) - {s.document_id for s in sources})
    last = max((d["indexed_at"] for d in indexed.values() if d["indexed_at"]), default=None)
    age_s = None
    if last:
        age_s = (datetime.now(timezone.utc) - datetime.fromisoformat(last)).total_seconds()
    out = {"stale": stale, "missing": missing, "removed_from_source": removed,
           "fresh": not (stale or missing or removed), "last_indexed_at": last,
           "index_age_seconds": round(age_s, 1) if age_s is not None else None}
    REGISTRY.set("tkr_index_stale_documents", len(stale))
    REGISTRY.set("tkr_index_missing_documents", len(missing))
    if age_s is not None:
        REGISTRY.set("tkr_index_age_seconds", age_s)
    return out


def readiness(index: IndexManager) -> dict:
    checks = {}
    try:
        index.store.query("SELECT 1")
        checks["metadata_store"] = "ok"
    except Exception as e:  # pragma: no cover
        checks["metadata_store"] = f"error: {e}"
    try:
        index.vectors.count()
        checks["vector_store"] = "ok"
    except Exception as e:  # pragma: no cover
        checks["vector_store"] = f"error: {e}"
    checks["encoder"] = "ok" if index.encoder is not None else "not fitted (run ingestion)"
    checks["keyword_index"] = "ok" if len(index.bm25) > 0 else "empty"
    return {"ready": all(v == "ok" for v in checks.values()), "checks": checks}
