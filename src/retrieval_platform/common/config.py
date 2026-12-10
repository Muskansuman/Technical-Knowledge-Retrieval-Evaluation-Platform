"""Configuration loading. YAML files in configs/ hold defaults; environment
variables (TKR_*) override deployment-specific values such as paths and keys."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]


def load_yaml(name: str, config_dir: Path | None = None) -> dict[str, Any]:
    path = (config_dir or REPO_ROOT / "configs") / name
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@dataclass
class Settings:
    data_dir: Path = field(default_factory=lambda: Path(os.environ.get("TKR_DATA_DIR", REPO_ROOT / "data")))
    index_dir: Path = field(default_factory=lambda: Path(os.environ.get("TKR_INDEX_DIR", REPO_ROOT / ".index")))
    config_dir: Path = field(default_factory=lambda: Path(os.environ.get("TKR_CONFIG_DIR", REPO_ROOT / "configs")))
    admin_api_key: str | None = field(default_factory=lambda: os.environ.get("TKR_ADMIN_API_KEY") or None)
    log_queries: bool = field(default_factory=lambda: os.environ.get("TKR_LOG_QUERIES", "false").lower() == "true")
    chunker: str | None = field(default_factory=lambda: os.environ.get("TKR_CHUNKER") or None)

    def ingestion(self) -> dict[str, Any]:
        return load_yaml("ingestion.yaml", self.config_dir)

    def chunking(self) -> dict[str, Any]:
        return load_yaml("chunking.yaml", self.config_dir)

    def retrieval(self) -> dict[str, Any]:
        return load_yaml("retrieval.yaml", self.config_dir)

    def evaluation(self) -> dict[str, Any]:
        return load_yaml("evaluation.yaml", self.config_dir)

    def glossary(self) -> dict[str, Any]:
        return load_yaml("glossary.yaml", self.config_dir)

    @property
    def sample_docs_dir(self) -> Path:
        return self.data_dir / "sample_docs"
