"""Index lifecycle: full builds, idempotent upserts, deletions, recovery and health.

Update protocol (no mixed old/new visibility):
  1. stage   - insert new chunk rows with status='staged' under generation g+1
  2. vectors - encode and write vectors with ids '<chunk_id>@g<g+1>'
  3. switch  - ONE SQLite transaction: old generation -> 'retired', new -> 'active',
               document row updated
  4. cleanup - delete retired vectors and rows; rebuild the BM25 snapshot
A failure in 1-2 leaves the previous generation active and removes the staged
data. A crash between 3 and 4 leaves only retired rows/orphan vectors, which
retrieval never returns (it filters on status='active') and recover() removes.
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from ..chunking.chunker import BaseChunker
from ..common.schemas import ParsedDocument
from ..embeddings.encoder import LSAEncoder, make_encoder
from .keyword_index import BM25Index
from .metadata_store import MetadataStore, utcnow
from .vector_store import ChromaVectorStore


class InjectedFault(RuntimeError):
    """Raised by test fault hooks to simulate dependency failures."""


@dataclass
class UpsertResult:
    document_id: str
    outcome: str  # added | updated | unchanged | skipped_stale_event | failed
    chunks: int = 0
    generation: int | None = None
    error: str | None = None


class IndexManager:
    def __init__(self, index_dir: Path | None, chunker: BaseChunker, embedding_cfg: dict,
                 bm25_cfg: dict | None = None, fault_hook: Callable[[str], None] | None = None):
        self.index_dir = index_dir
        self.chunker = chunker
        self.embedding_cfg = embedding_cfg
        tag = chunker.name
        if index_dir is None:  # in-memory (tests)
            import tempfile
            self._tmp = tempfile.TemporaryDirectory()
            base = Path(self._tmp.name)
            self.vectors = ChromaVectorStore(None, f"chunks-{tag}")
        else:
            base = index_dir / tag
            self.vectors = ChromaVectorStore(base / "chroma", f"chunks-{tag}")
        self.base = base
        self.store = MetadataStore(base / "metadata.sqlite")
        self.bm25 = BM25Index(**(bm25_cfg or {}))
        self.encoder = self._load_encoder()
        self.fault_hook = fault_hook or (lambda stage: None)
        self._write_lock = threading.Lock()
        self.recover()
        self.refresh_keyword_index()

    # encoder -----------------------------------------------------------------
    @property
    def _encoder_path(self) -> Path:
        return self.base / "encoder.joblib"

    def _load_encoder(self):
        if self.embedding_cfg.get("backend", "lsa") == "lsa":
            if self._encoder_path.exists():
                return LSAEncoder.load(self._encoder_path)
            return None
        return make_encoder(self.embedding_cfg)

    @property
    def encoder_version(self) -> str:
        return self.encoder.version if self.encoder is not None else "none"

    # builds ------------------------------------------------------------------
    def build_full(self, docs: list[tuple[ParsedDocument, str]]) -> list[UpsertResult]:
        """Rebuild everything from scratch: fit the encoder on all chunks, then upsert."""
        with self._write_lock:
            self.vectors.reset()
            with self.store.transaction() as c:
                c.execute("DELETE FROM chunks")
                c.execute("DELETE FROM documents")
            enc = make_encoder(self.embedding_cfg)
            all_chunks = [ch.index_text for d, _ in docs for ch in self.chunker.chunk(d)]
            enc.fit(all_chunks)
            enc.save(self._encoder_path)
            self.encoder = enc
        results = [self.upsert_document(d, h, force=True) for d, h in docs]
        self.store.audit("build_full", None, "ok", {"documents": len(docs), "encoder": self.encoder_version})
        return results

    # upsert ------------------------------------------------------------------
    def upsert_document(self, doc: ParsedDocument, content_hash: str, *, force: bool = False) -> UpsertResult:
        src = doc.source
        if self.encoder is None:
            return UpsertResult(src.document_id, "failed", error="encoder not fitted; run a full build first")
        with self._write_lock:
            existing = self.store.get_document(src.document_id)
            if existing and existing["status"] == "active" and not force:
                same = (existing["content_hash"] == content_hash
                        and existing["chunker_version"] == f"{self.chunker.name}-{self.chunker.version}"
                        and existing["encoder_version"] == self.encoder_version
                        and existing["updated_at"] == src.updated_at)
                if same:
                    self.store.audit("upsert", src.document_id, "unchanged")
                    return UpsertResult(src.document_id, "unchanged", existing["chunk_count"], existing["generation"])
                if existing["updated_at"] and src.updated_at and src.updated_at < existing["updated_at"]:
                    self.store.audit("upsert", src.document_id, "skipped_stale_event",
                                     {"incoming_updated_at": src.updated_at, "indexed_updated_at": existing["updated_at"]})
                    return UpsertResult(src.document_id, "skipped_stale_event", existing["chunk_count"],
                                        existing["generation"])
            gen = (existing["generation"] if existing else 0) + 1
            chunks = self.chunker.chunk(doc)
            rows = []
            for ch in chunks:
                r = ch.to_dict()
                r.update(vector_id=f"{ch.chunk_id}@g{gen}", generation=gen, status="staged",
                         section_path=json.dumps(ch.section_path),
                         section_keys=json.dumps(ch.section_keys))
                rows.append(r)
            staged_ids = [r["vector_id"] for r in rows]
            try:
                with self.store.transaction() as c:
                    self.store.insert_chunks(c, rows)
                self.fault_hook("after_stage")
                vecs = self.encoder.encode([r["index_text"] for r in rows])
                self.fault_hook("before_vector_write")
                self.vectors.add(staged_ids, vecs, [
                    {"document_id": r["document_id"], "product": r["product"], "version": r["version"],
                     "document_type": r["document_type"], "generation": gen} for r in rows])
                self.fault_hook("after_vector_write")
                # Pre-load the staged chunks into the keyword snapshot so keyword search can
                # serve the new generation the moment the switch commits (visibility is still
                # decided by SQLite status, so staged rows are not returned before that).
                self.refresh_keyword_index(include_staged=(src.document_id, gen))
                with self.store.transaction() as c:
                    c.execute("UPDATE chunks SET status='retired' WHERE document_id=? AND generation<>?",
                              (src.document_id, gen))
                    c.execute("UPDATE chunks SET status='active' WHERE document_id=? AND generation=?",
                              (src.document_id, gen))
                    c.execute(
                        "INSERT INTO documents (document_id, source_uri, title, product, version, document_type,"
                        " published_at, updated_at, content_hash, status, access_groups, generation, chunk_count,"
                        " chunker_version, encoder_version, indexed_at, deleted_at)"
                        " VALUES (?,?,?,?,?,?,?,?,?,'active',?,?,?,?,?,?,NULL)"
                        " ON CONFLICT(document_id) DO UPDATE SET source_uri=excluded.source_uri,"
                        " title=excluded.title, product=excluded.product, version=excluded.version,"
                        " document_type=excluded.document_type, published_at=excluded.published_at,"
                        " updated_at=excluded.updated_at, content_hash=excluded.content_hash, status='active',"
                        " access_groups=excluded.access_groups, generation=excluded.generation,"
                        " chunk_count=excluded.chunk_count, chunker_version=excluded.chunker_version,"
                        " encoder_version=excluded.encoder_version, indexed_at=excluded.indexed_at,"
                        " deleted_at=NULL",
                        (src.document_id, src.source_uri, doc.title, src.product, src.version, src.document_type,
                         src.published_at, src.updated_at, content_hash, json.dumps(src.access_groups), gen,
                         len(rows), f"{self.chunker.name}-{self.chunker.version}", self.encoder_version, utcnow()))
            except Exception as e:  # roll back staged data; previous generation stays active
                self._discard(src.document_id, gen, staged_ids)
                self.refresh_keyword_index()
                self.store.audit("upsert", src.document_id, "failed", {"error": str(e), "generation": gen})
                return UpsertResult(src.document_id, "failed", error=str(e))
            self.fault_hook("after_switch")
            self._cleanup_retired(src.document_id)
            self.refresh_keyword_index()
            outcome = "updated" if existing and existing["status"] == "active" else "added"
            self.store.audit("upsert", src.document_id, outcome, {"generation": gen, "chunks": len(rows)})
            return UpsertResult(src.document_id, outcome, len(rows), gen)

    def _discard(self, document_id: str, gen: int, vector_ids: list[str]) -> None:
        try:
            self.vectors.delete(vector_ids)
        except Exception:
            pass  # orphans are reported by health() and removed by recover()
        self.store.execute("DELETE FROM chunks WHERE document_id=? AND generation=? AND status='staged'",
                           (document_id, gen))

    def _cleanup_retired(self, document_id: str | None = None) -> None:
        ids = self.store.vector_ids(status="retired", document_id=document_id)
        if ids:
            self.vectors.delete(ids)
            q = ",".join("?" * len(ids))
            self.store.execute(f"DELETE FROM chunks WHERE vector_id IN ({q})", ids)

    # delete ------------------------------------------------------------------
    def delete_document(self, document_id: str) -> dict:
        with self._write_lock:
            existing = self.store.get_document(document_id)
            if not existing or existing["status"] != "active":
                self.store.audit("delete", document_id, "not_found")
                return {"document_id": document_id, "outcome": "not_found"}
            ids = self.store.vector_ids(document_id=document_id)
            with self.store.transaction() as c:
                c.execute("DELETE FROM chunks WHERE document_id=?", (document_id,))
                # Tombstone keeps the id and timestamps only - no content, hash or title.
                c.execute("UPDATE documents SET status='deleted', deleted_at=?, content_hash=NULL, title=NULL,"
                          " chunk_count=0 WHERE document_id=?", (utcnow(), document_id))
            self.refresh_keyword_index()
            vector_error = None
            try:
                self.fault_hook("delete_vectors")
                self.vectors.delete(ids)
            except Exception as e:
                vector_error = str(e)
            verified = self.verify_absent(document_id)
            outcome = "deleted" if verified["absent"] else "deleted_pending_vector_cleanup"
            self.store.audit("delete", document_id, outcome, {"chunks_removed": len(ids), "vector_error": vector_error})
            return {"document_id": document_id, "outcome": outcome, "chunks_removed": len(ids), **verified}

    def verify_absent(self, document_id: str) -> dict:
        in_sql = len(self.store.vector_ids(document_id=document_id))
        in_bm25 = sum(1 for v in self.bm25.vector_ids() if v.startswith(document_id + ":"))
        in_vec = len(self.vectors.col.get(where={"document_id": document_id}, include=[])["ids"])
        return {"absent": in_sql == 0 and in_bm25 == 0 and in_vec == 0,
                "remaining": {"metadata": in_sql, "keyword": in_bm25, "vector": in_vec}}

    # maintenance -------------------------------------------------------------
    def refresh_keyword_index(self, include_staged: tuple[str, int] | None = None) -> None:
        rows = self.store.active_chunks()
        if include_staged:
            rows += self.store.staged_chunks(*include_staged)
        self.bm25.rebuild(rows)

    def recover(self) -> dict:
        """Remove leftovers of interrupted jobs: staged/retired rows and orphan vectors."""
        stale = self.store.vector_ids(status="staged") + self.store.vector_ids(status="retired")
        if stale:
            q = ",".join("?" * len(stale))
            self.store.execute(f"DELETE FROM chunks WHERE vector_id IN ({q})", stale)
        known = set(self.store.vector_ids())
        orphans = [i for i in self.vectors.all_ids() if i not in known]
        self.vectors.delete(orphans)
        return {"removed_rows": len(stale), "removed_orphan_vectors": len(orphans)}

    def health(self) -> dict:
        active = set(self.store.vector_ids(status="active"))
        vec_ids = set(self.vectors.all_ids())
        bm25_ids = set(self.bm25.vector_ids())
        docs = self.store.documents("active")
        hashes = [d["content_hash"] for d in docs]
        dup_chunks = self.store.query(
            "SELECT COUNT(*) FROM (SELECT content_hash FROM chunks WHERE status='active'"
            " GROUP BY content_hash HAVING COUNT(*)>1)")[0][0]
        last = max((d["indexed_at"] for d in docs if d["indexed_at"]), default=None)
        failed_jobs = self.store.query("SELECT COUNT(*) FROM jobs WHERE status IN ('failed','partially_failed')")[0][0]
        return {
            "active_documents": len(docs),
            "deleted_documents": len(self.store.documents("deleted")),
            "active_chunks": len(active),
            "vector_count": len(vec_ids),
            "keyword_count": len(bm25_ids),
            "orphan_vectors": len(vec_ids - active),
            "missing_vectors": len(active - vec_ids),
            "keyword_out_of_sync": len(active ^ bm25_ids),
            "duplicate_documents": len(hashes) - len(set(hashes)),
            "duplicate_chunks": dup_chunks,
            "staged_or_retired_rows": len(self.store.vector_ids(status="staged")) + len(self.store.vector_ids(status="retired")),
            "failed_jobs": failed_jobs,
            "last_indexed_at": last,
            "chunker_version": f"{self.chunker.name}-{self.chunker.version}",
            "encoder_version": self.encoder_version,
            "encoder_fitted_on_chunks": getattr(self.encoder, "fitted_on", None),
            "healthy": len(vec_ids ^ active) == 0 and not (active ^ bm25_ids),
        }
