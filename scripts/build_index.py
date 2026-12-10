"""Full index rebuild for one or both chunkers. Usage: python scripts/build_index.py [--chunker structure fixed]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from retrieval_platform.bootstrap import build_platform  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunker", nargs="+", default=["structure"])
    args = ap.parse_args()
    ok = True
    for ch in args.chunker:
        p = build_platform(chunker=ch)
        rep = p.pipeline.run(full_rebuild=True)
        h = rep.health
        print(f"{ch}: {rep.summary()} docs={h['active_documents']} chunks={h['active_chunks']} "
              f"encoder={h['encoder_version']} healthy={h['healthy']}")
        ok &= rep.status == "succeeded" and h["healthy"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
