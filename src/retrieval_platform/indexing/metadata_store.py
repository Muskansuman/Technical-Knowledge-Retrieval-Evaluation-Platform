"""SQLite store for documents, chunks, jobs and audit events.

SQLite is the source of truth for what is *visible*: a chunk is retrievable
only if its row has status='active'. Vector and keyword indexes may briefly
hold extra (staged or orphaned) entries; retrieval always filters through this
table, so a failed or in-flight update can never expose a mix of old and new
chunks.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  document_id TEXT PRIMARY KEY,
  source_uri TEXT, title TEXT, product TEXT, version TEXT, document_type TEXT,
  published_at TEXT, updated_at TEXT, content_hash TEXT, status TEXT NOT NULL,
  access_groups TEXT, generation INTEGER NOT NULL DEFAULT 0, chunk_count INTEGER DEFAULT 0,
  chunker_version TEXT, encoder_version TEXT, indexed_at TEXT, deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS chunks (
  vector_id TEXT PRIMARY KEY,           -- '<chunk_id>@g<generation>' (id used in the vector store)
  chunk_id TEXT NOT NULL, document_id TEXT NOT NULL, generation INTEGER NOT NULL,
  status TEXT NOT NULL,                 -- staged | active | retired
  text TEXT NOT NULL, index_text TEXT NOT NULL, section_path TEXT, section_key TEXT, section_keys TEXT,
  page_number INTEGER, char_start INTEGER, char_end INTEGER, source_uri TEXT,
  product TEXT, version TEXT, document_type TEXT, content_hash TEXT, chunker_version TEXT
);
CREATE INDEX IF NOT EXISTS ix_chunks_doc ON chunks(document_id, generation, status);
CREATE INDEX IF NOT EXISTS ix_chunks_status ON chunks(status);
CREATE TABLE IF NOT EXISTS jobs (
  job_id TEXT PRIMARY KEY, job_type TEXT, status TEXT, created_at TEXT, started_at TEXT,
  finished_at TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS audit_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, action TEXT, document_id TEXT, outcome TEXT, detail TEXT
);
"""

CHUNK_COLS = ["vector_id", "chunk_id", "document_id", "generation", "status", "text", "index_text",
              "section_path", "section_key", "section_keys", "page_number", "char_start", "char_end", "source_uri",
              "product", "version", "document_type", "content_hash", "chunker_version"]


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class MetadataStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @contextmanager
    def transaction(self):
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield self._conn
                self._conn.execute("COMMIT")
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise

    def query(self, sql: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, tuple(params)).fetchall()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> None:
        with self._lock:
            self._conn.execute(sql, tuple(params))

    # documents ---------------------------------------------------------------
    def get_document(self, document_id: str) -> dict | None:
        rows = self.query("SELECT * FROM documents WHERE document_id=?", (document_id,))
        if not rows:
            return None
        d = dict(rows[0])
        d["access_groups"] = json.loads(d["access_groups"] or "[]")
        return d

    def documents(self, status: str | None = "active") -> list[dict]:
        sql = "SELECT * FROM documents" + (" WHERE status=?" if status else "")
        rows = self.query(sql, (status,) if status else ())
        out = []
        for r in rows:
            d = dict(r)
            d["access_groups"] = json.loads(d["access_groups"] or "[]")
            out.append(d)
        return out

    # chunks ------------------------------------------------------------------
    def insert_chunks(self, conn: sqlite3.Connection, rows: list[dict]) -> None:
        conn.executemany(
            f"INSERT INTO chunks ({','.join(CHUNK_COLS)}) VALUES ({','.join('?' * len(CHUNK_COLS))})",
            [tuple(r[c] for c in CHUNK_COLS) for r in rows],
        )

    def active_chunks(self, vector_ids: list[str] | None = None) -> list[dict]:
        if vector_ids is None:
            rows = self.query("SELECT * FROM chunks WHERE status='active' ORDER BY document_id, char_start")
        else:
            if not vector_ids:
                return []
            q = ",".join("?" * len(vector_ids))
            rows = self.query(f"SELECT * FROM chunks WHERE status='active' AND vector_id IN ({q})", vector_ids)
        out = []
        for r in rows:
            d = dict(r)
            d["section_path"] = json.loads(d["section_path"] or "[]")
            d["section_keys"] = json.loads(d["section_keys"] or "[]")
            out.append(d)
        return out

    def staged_chunks(self, document_id: str, generation: int) -> list[dict]:
        rows = self.query("SELECT * FROM chunks WHERE status='staged' AND document_id=? AND generation=?",
                          (document_id, generation))
        out = []
        for r in rows:
            d = dict(r)
            d["section_path"] = json.loads(d["section_path"] or "[]")
            d["section_keys"] = json.loads(d["section_keys"] or "[]")
            out.append(d)
        return out

    def vector_ids(self, *, status: str | None = None, document_id: str | None = None,
                   generation: int | None = None, exclude_generation: int | None = None) -> list[str]:
        sql, params = "SELECT vector_id FROM chunks WHERE 1=1", []
        if status:
            sql += " AND status=?"; params.append(status)
        if document_id:
            sql += " AND document_id=?"; params.append(document_id)
        if generation is not None:
            sql += " AND generation=?"; params.append(generation)
        if exclude_generation is not None:
            sql += " AND generation<>?"; params.append(exclude_generation)
        return [r[0] for r in self.query(sql, params)]

    # jobs & audit ------------------------------------------------------------
    def create_job(self, job_type: str, detail: dict | None = None) -> str:
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        self.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?)",
                     (job_id, job_type, "queued", utcnow(), None, None, json.dumps(detail or {})))
        return job_id

    def update_job(self, job_id: str, status: str, detail: dict | None = None) -> None:
        now = utcnow()
        if status == "running":
            self.execute("UPDATE jobs SET status=?, started_at=? WHERE job_id=?", (status, now, job_id))
        elif status in ("succeeded", "failed", "partially_failed"):
            self.execute("UPDATE jobs SET status=?, finished_at=?, detail=? WHERE job_id=?",
                         (status, now, json.dumps(detail or {}), job_id))
        else:
            self.execute("UPDATE jobs SET status=? WHERE job_id=?", (status, job_id))

    def get_job(self, job_id: str) -> dict | None:
        rows = self.query("SELECT * FROM jobs WHERE job_id=?", (job_id,))
        if not rows:
            return None
        d = dict(rows[0])
        d["detail"] = json.loads(d["detail"] or "{}")
        return d

    def audit(self, action: str, document_id: str | None, outcome: str, detail: dict | None = None) -> None:
        self.execute("INSERT INTO audit_events(at, action, document_id, outcome, detail) VALUES (?,?,?,?,?)",
                     (utcnow(), action, document_id, outcome, json.dumps(detail or {})))
