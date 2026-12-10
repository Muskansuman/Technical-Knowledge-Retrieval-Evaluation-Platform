"""Print index health, freshness, and optionally the chunks of one document.

Usage: python scripts/inspect_index.py [--chunker structure] [--doc DOCUMENT_ID] [--recover]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from retrieval_platform.bootstrap import build_platform  # noqa: E402
from retrieval_platform.observability.health import freshness  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunker", default=None)
    ap.add_argument("--doc", default=None)
    ap.add_argument("--recover", action="store_true", help="remove staged/retired rows and orphan vectors")
    args = ap.parse_args()
    p = build_platform(chunker=args.chunker)
    out = {"health": p.index.health(), "freshness": freshness(p.index, p.connector)}
    if args.recover:
        out["recover"] = p.index.recover()
    if args.doc:
        out["document"] = p.index.store.get_document(args.doc)
        out["chunks"] = [{k: c[k] for k in ("chunk_id", "section_key", "page_number", "char_start", "char_end",
                                             "generation")} | {"preview": c["text"][:80]}
                         for c in p.index.store.active_chunks() if c["document_id"] == args.doc]
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
