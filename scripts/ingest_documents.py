"""Ingest approved sources into the index (incremental by default).

Usage: python scripts/ingest_documents.py [--full] [--chunker structure|fixed] [--doc ID ...]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from retrieval_platform.bootstrap import build_platform  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="rebuild from scratch (refits the LSA encoder)")
    ap.add_argument("--chunker", default=None)
    ap.add_argument("--doc", nargs="*", default=None, help="limit to these document ids")
    args = ap.parse_args()
    p = build_platform(chunker=args.chunker)
    job_id = p.index.store.create_job("ingest", vars(args))
    p.index.store.update_job(job_id, "running")
    rep = p.pipeline.run(full_rebuild=args.full, document_ids=args.doc, job_id=job_id)
    p.index.store.update_job(job_id, rep.status, rep.to_dict())
    print(json.dumps({"job_id": job_id, **rep.summary(), "results": rep.results, "warnings": rep.warnings,
                      "health": rep.health}, indent=1))
    return 0 if rep.status == "succeeded" else 1


if __name__ == "__main__":
    sys.exit(main())
