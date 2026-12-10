"""Wires configuration into connector, index manager, ingestion pipeline and retrieval service."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .chunking.chunker import make_chunker
from .common.config import Settings
from .indexing.index_manager import IndexManager
from .ingestion.connectors.local import LocalManifestConnector
from .ingestion.pipeline import IngestionPipeline
from .retrieval.service import RetrievalService


@dataclass
class Platform:
    settings: Settings
    connector: LocalManifestConnector
    index: IndexManager
    pipeline: IngestionPipeline
    service: RetrievalService


def build_platform(settings: Settings | None = None, *, chunker: str | None = None,
                   index_dir: Path | None | str = "default", source_dir: Path | None = None,
                   retrieval_overrides: dict | None = None, fault_hook=None) -> Platform:
    s = settings or Settings()
    ing = s.ingestion()
    rcfg = {**s.retrieval(), **(retrieval_overrides or {})}
    ch = make_chunker(s.chunking(), chunker or s.chunker)
    idx_dir = s.index_dir if index_dir == "default" else index_dir
    connector = LocalManifestConnector(source_dir or (s.data_dir / ing.get("source_dir", "sample_docs")),
                                       ing.get("manifest", "manifest.json"), ing.get("max_file_bytes", 20_000_000))
    index = IndexManager(idx_dir, ch, rcfg.get("embedding", {}), rcfg.get("bm25", {}), fault_hook=fault_hook)
    pipeline = IngestionPipeline(connector, index, ing.get("quality", {}))
    service = RetrievalService(index, rcfg, s.glossary(), log_queries=s.log_queries)
    return Platform(s, connector, index, pipeline, service)
