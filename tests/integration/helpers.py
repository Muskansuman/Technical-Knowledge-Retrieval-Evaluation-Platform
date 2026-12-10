from __future__ import annotations

import json
from pathlib import Path

from retrieval_platform.indexing.index_manager import InjectedFault

BGP_DOC = "r500-bgp-configuration"
BGP_FILE = "r500-bgp-configuration.md"


def set_manifest(corpus_dir: Path, document_id: str, **fields) -> None:
    mpath = corpus_dir / "manifest.json"
    m = json.loads(mpath.read_text())
    for e in m:
        if e["document_id"] == document_id:
            e.update(fields)
    mpath.write_text(json.dumps(m, indent=2))


def remove_from_manifest(corpus_dir: Path, document_id: str) -> None:
    mpath = corpus_dir / "manifest.json"
    m = [e for e in json.loads(mpath.read_text()) if e["document_id"] != document_id]
    mpath.write_text(json.dumps(m, indent=2))


def edit_bgp(corpus_dir: Path, keepalive: str, updated_at: str) -> None:
    f = corpus_dir / BGP_FILE
    text = f.read_text()
    import re
    text = re.sub(r"default keepalive interval is \S+ seconds", f"default keepalive interval is {keepalive} seconds", text)
    f.write_text(text)
    set_manifest(corpus_dir, BGP_DOC, updated_at=updated_at)


class FaultSwitch:
    """Fault hook that raises once at an armed stage."""

    def __init__(self):
        self.armed: set[str] = set()
        self.fired: list[str] = []

    def arm(self, stage: str) -> None:
        self.armed.add(stage)

    def __call__(self, stage: str) -> None:
        if stage in self.armed:
            self.armed.discard(stage)
            self.fired.append(stage)
            raise InjectedFault(f"injected failure at {stage}")
