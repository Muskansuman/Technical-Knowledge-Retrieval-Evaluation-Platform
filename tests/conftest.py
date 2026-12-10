from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from retrieval_platform.bootstrap import build_platform
from retrieval_platform.common.config import REPO_ROOT, Settings

SAMPLE_DOCS = REPO_ROOT / "data" / "sample_docs"


@pytest.fixture
def corpus_dir(tmp_path) -> Path:
    """A private, mutable copy of the approved sample corpus."""
    d = tmp_path / "sample_docs"
    shutil.copytree(SAMPLE_DOCS, d)
    return d


@pytest.fixture
def make_platform(tmp_path, corpus_dir):
    def _make(chunker: str = "structure", fault_hook=None, index_dir: Path | None = None):
        p = build_platform(Settings(), chunker=chunker, index_dir=index_dir or (tmp_path / "index"),
                           source_dir=corpus_dir, fault_hook=fault_hook)
        return p
    return _make


@pytest.fixture
def platform(make_platform):
    p = make_platform()
    rep = p.pipeline.run(full_rebuild=True)
    assert rep.status == "succeeded", rep.results
    return p


@pytest.fixture(scope="session")
def shared_platform(tmp_path_factory):
    """Read-only platform shared by retrieval tests (do not mutate)."""
    base = tmp_path_factory.mktemp("shared")
    p = build_platform(Settings(), chunker="structure", index_dir=base / "index")
    p.pipeline.run(full_rebuild=True)
    return p
