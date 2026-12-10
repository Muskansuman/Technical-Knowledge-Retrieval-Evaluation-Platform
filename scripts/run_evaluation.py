"""Run the retrieval experiment matrix and write artifacts.

For each chunker (fixed, structure) the index is rebuilt in a fresh directory,
then every configuration in evaluation.runner.EXPERIMENTS is run over the
golden set. Outputs (artifacts/evaluation/):
  run_<timestamp>.json   full results incl. per-query rankings and slices
  latest.json            copy of the newest run
  summary.csv            one row per (chunker, config, split)
  per_query_<chunker>_<config>.csv

Usage:
  python scripts/run_evaluation.py [--chunkers structure fixed] [--configs hybrid ...]
                                   [--update-baseline] [--check-regression]
"""
from __future__ import annotations

import argparse
import csv
import json
import platform
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from retrieval_platform.bootstrap import build_platform  # noqa: E402
from retrieval_platform.common.config import Settings  # noqa: E402
from retrieval_platform.evaluation import dataset, regression, runner  # noqa: E402

def section_keys_in_corpus(p) -> set[str]:
    from retrieval_platform.common.schemas import section_key
    from retrieval_platform.ingestion.parsers import parse
    srcs, _ = p.connector.discover()
    return {section_key(s.document_id, sp.key_slug) for s in srcs for sp in parse(s, p.connector.read(s)).sections}


HEADLINE = ["precision@5", "recall@5", "recall@10", "mrr@10", "ndcg@5", "ndcg@10", "hit@1"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunkers", nargs="+", default=["structure", "fixed"])
    ap.add_argument("--configs", nargs="+", default=[c.name for c in runner.EXPERIMENTS])
    ap.add_argument("--out", default=str(ROOT / "artifacts" / "evaluation"))
    ap.add_argument("--update-baseline", action="store_true")
    ap.add_argument("--check-regression", action="store_true")
    args = ap.parse_args()

    s = Settings()
    ecfg = s.evaluation()
    queries, ds_version = dataset.load(s.data_dir / ecfg["golden_set"])
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    rcfg = s.retrieval()
    run = {
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset_version": ds_version,
        "n_queries": {"dev": sum(q.split == "dev" for q in queries), "test": sum(q.split == "test" for q in queries)},
        "environment": {"python": platform.python_version(), "platform": platform.platform(),
                        "processor": platform.processor() or platform.machine()},
        "retrieval_config": {k: rcfg[k] for k in ("embedding", "bm25", "candidate_k", "rrf_k", "rewrite_weight",
                                                  "reranker")},
        "chunking_config": s.chunking(),
        "retrieval_depth": ecfg["retrieval_depth"],
        "results": {},
    }
    configs = [c for c in runner.EXPERIMENTS if c.name in args.configs]
    for chunker in args.chunkers:
        tmp = Path(tempfile.mkdtemp(prefix=f"tkr-eval-{chunker}-"))
        try:
            p = build_platform(s, chunker=chunker, index_dir=tmp)
            t0 = time.perf_counter()
            rep = p.pipeline.run(full_rebuild=True)
            build_s = time.perf_counter() - t0
            known = section_keys_in_corpus(p)
            problems = dataset.validate(queries, known)
            if problems:
                print("golden set problems:\n  " + "\n  ".join(problems))
                return 2
            run["results"][chunker] = {"index": {**p.index.health(), "build_seconds": round(build_s, 3),
                                                 "ingest": rep.summary()}, "configs": {}}
            for cfg in configs:
                res = runner.run(p.service, queries, cfg, depth=ecfg["retrieval_depth"],
                                 repeats=ecfg.get("timing_repeats", 1))
                run["results"][chunker]["configs"][cfg.name] = res
                t = res["by_split"]["test"]
                print(f"{chunker:9s} {cfg.name:24s} test: R@5={t['recall@5']:.3f} MRR={t['mrr@10']:.3f} "
                      f"nDCG@5={t['ndcg@5']:.3f} P@5={t['precision@5']:.3f}  p50={res['latency_ms']['p50']}ms")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    stamp = run["run_at"].replace(":", "").replace("-", "")
    (out_dir / f"run_{stamp}.json").write_text(json.dumps(run, indent=1))
    (out_dir / "latest.json").write_text(json.dumps(run, indent=1))
    with open(out_dir / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["chunker", "config", "split", "n", *HEADLINE, "empty_result_rate", "latency_p50_ms",
                    "latency_p95_ms"])
        for ch, r in run["results"].items():
            for name, res in r["configs"].items():
                for sp, m in res["by_split"].items():
                    w.writerow([ch, name, sp, m["n"], *[m[k] for k in HEADLINE], m["empty_result_rate"],
                                res["latency_ms"]["p50"], res["latency_ms"]["p95"]])
    for ch, r in run["results"].items():
        for name, res in r["configs"].items():
            with open(out_dir / f"per_query_{ch}_{name.replace('+', '_')}.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["query_id", "split", "category", "query_form", "difficulty", "query", "recall@5",
                            "mrr@10", "ndcg@5", "top5_sections"])
                for q in res["per_query"]:
                    m = q["metrics"]
                    w.writerow([q["query_id"], q["split"], q["category"], q["query_form"], q["difficulty"],
                                q["query"], round(m["recall@5"], 4), round(m["mrr@10"], 4), round(m["ndcg@5"], 4),
                                " ".join(q["ranking"][:5])])

    reg = ecfg["regression"]
    current = run["results"].get(reg["chunker"], {}).get("configs", {}).get(reg["config"])
    baseline_path = ROOT / reg["baseline"]
    if args.update_baseline and current:
        baseline_path.write_text(json.dumps({"dataset_version": ds_version, "chunker": reg["chunker"],
                                             **current}, indent=1))
        print(f"baseline updated: {baseline_path.relative_to(ROOT)}")
    if args.check_regression:
        if not current or not baseline_path.exists():
            print("regression check skipped: missing current run or baseline")
            return 1
        cmp = regression.compare(current, json.loads(baseline_path.read_text()), reg["max_drop"], reg["split"])
        (out_dir / "regression_report.json").write_text(json.dumps(cmp, indent=1))
        for c in cmp["checks"]:
            print(f"  {'PASS' if c['ok'] else 'FAIL'} {c['metric']}: baseline {c['baseline']} -> {c['current']} "
                  f"(delta {c['delta']:+}, max drop {c['max_drop']})")
        return 0 if cmp["passed"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
