"""Ingestion orchestrator: discover -> read -> parse/normalize -> validate -> chunk/embed/index -> verify -> audit."""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from ..common.schemas import ParsedDocument, SourceDocument
from ..common.text import sha256_bytes
from ..indexing.index_manager import IndexManager
from .connectors.local import LocalManifestConnector
from .parsers import parse
from .quality import check_document


@dataclass
class IngestReport:
    job_id: str | None
    mode: str
    results: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    duration_s: float = 0.0
    health: dict = field(default_factory=dict)

    @property
    def status(self) -> str:
        failed = sum(r["outcome"] in ("failed", "rejected") for r in self.results)
        if failed == 0:
            return "succeeded"
        return "failed" if failed == len(self.results) else "partially_failed"

    def summary(self) -> dict:
        counts: dict[str, int] = {}
        for r in self.results:
            counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
        return {"status": self.status, "counts": counts, "duration_s": round(self.duration_s, 3)}

    def to_dict(self) -> dict:
        return {**asdict(self), "summary": self.summary()}


class IngestionPipeline:
    def __init__(self, connector: LocalManifestConnector, index: IndexManager, quality_cfg: dict | None = None):
        self.connector = connector
        self.index = index
        self.quality_cfg = quality_cfg or {}

    def _prepare(self, sources: list[SourceDocument], report: IngestReport) -> list[tuple[ParsedDocument, str]]:
        ready, seen_hashes = [], {}
        for d in self.index.store.documents("active"):
            seen_hashes[d["document_id"]] = d["content_hash"]
        for src in sources:
            try:
                data = self.connector.read(src)
                h = sha256_bytes(data)
                parsed = parse(src, data)
            except Exception as e:  # unreadable, unsupported or corrupt file
                report.results.append({"document_id": src.document_id, "outcome": "rejected", "errors": [str(e)]})
                continue
            q = check_document(parsed, min_chars=self.quality_cfg.get("min_chars", 200),
                               max_replacement_ratio=self.quality_cfg.get("max_replacement_ratio", 0.01),
                               known_hashes=seen_hashes, content_hash=h)
            if not q.ok:
                report.results.append({"document_id": src.document_id, "outcome": "rejected", "errors": q.errors})
                continue
            if q.warnings:
                report.warnings += [f"{src.document_id}: {w}" for w in q.warnings]
            seen_hashes[src.document_id] = h
            ready.append((parsed, h))
        return ready

    def run(self, *, full_rebuild: bool = False, document_ids: list[str] | None = None,
            job_id: str | None = None) -> IngestReport:
        t0 = time.perf_counter()
        report = IngestReport(job_id=job_id, mode="full" if full_rebuild else "incremental")
        sources, warnings = self.connector.discover()
        report.warnings += warnings
        if document_ids:
            wanted = set(document_ids)
            sources = [s for s in sources if s.document_id in wanted]
            missing = wanted - {s.document_id for s in sources}
            report.results += [{"document_id": m, "outcome": "rejected", "errors": ["not an approved source"]}
                               for m in sorted(missing)]
        ready = self._prepare(sources, report)
        if full_rebuild or self.index.encoder is None:
            results = self.index.build_full(ready)
            report.mode = "full"
        else:
            results = [self.index.upsert_document(d, h) for d, h in ready]
        report.results += [{k: v for k, v in r.__dict__.items() if v is not None} for r in results]
        report.health = self.index.health()
        report.duration_s = time.perf_counter() - t0
        return report
