"""Tune fusion and reranker parameters on the DEV split only.

Searches:
  1. rrf_k for hybrid retrieval
  2. rewrite_weight for hybrid+rewrite
  3. feature reranker weights (coordinate ascent) for hybrid+rerank
Objective: mean nDCG@5 on DEV queries, structure chunker. The TEST split is
never read. Prints the chosen values; copy them into configs/retrieval.yaml
(the script does not edit config files) and record the run in
artifacts/evaluation/tuning_log.json.
"""
from __future__ import annotations

import json
import shutil
import statistics
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from retrieval_platform.bootstrap import build_platform  # noqa: E402
from retrieval_platform.common.config import Settings  # noqa: E402
from retrieval_platform.evaluation import dataset, runner  # noqa: E402
from retrieval_platform.retrieval.reranker import FEATURES  # noqa: E402


def dev_score(p, queries, cfg) -> float:
    res = runner.run(p.service, queries, cfg, depth=20, splits=("dev",), warmup=False)
    return res["by_split"]["dev"]["ndcg@5"]


def main() -> None:
    s = Settings()
    queries, ds_version = dataset.load(s.data_dir / s.evaluation()["golden_set"])
    dev = [q for q in queries if q.split == "dev"]
    tmp = Path(tempfile.mkdtemp(prefix="tkr-tune-"))
    log = {"dataset_version": ds_version, "objective": "dev ndcg@5", "n_dev": len(dev)}
    try:
        p = build_platform(s, chunker="structure", index_dir=tmp)
        p.pipeline.run(full_rebuild=True)
        cfg = p.service.cfg

        rrf_scores = {}
        for k in (5, 10, 20, 30, 60, 100):
            cfg["rrf_k"] = k
            rrf_scores[k] = dev_score(p, dev, runner.RunConfig("hybrid", "hybrid"))
        best_k = max(rrf_scores, key=lambda k: (rrf_scores[k], k == 60))  # prefer the default on ties
        cfg["rrf_k"] = best_k
        log["rrf_k"] = {"scores": rrf_scores, "chosen": best_k}
        print("rrf_k", rrf_scores, "->", best_k)

        rw_scores = {}
        for w in (0.25, 0.5, 0.75, 1.0):
            cfg["rewrite_weight"] = w
            rw_scores[w] = dev_score(p, dev, runner.RunConfig("hybrid+rewrite", "hybrid", use_query_rewriting=True))
        best_w = max(rw_scores, key=lambda w: (rw_scores[w], w == 0.5))
        cfg["rewrite_weight"] = best_w
        log["rewrite_weight"] = {"scores": rw_scores, "chosen": best_w}
        print("rewrite_weight", rw_scores, "->", best_w)

        rr = runner.RunConfig("hybrid+rerank", "hybrid", use_reranking=True)
        weights = dict(p.service.reranker.weights)
        start = dev_score(p, dev, rr)
        best = start
        grid = (0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0)
        history = [{"weights": dict(weights), "dev_ndcg@5": start}]
        for _round in range(3):
            improved = False
            for f in FEATURES:
                for v in grid:
                    if v == weights[f]:
                        continue
                    trial = {**weights, f: v}
                    p.service.reranker.weights = trial
                    sc = dev_score(p, dev, rr)
                    if sc > best + 1e-4:
                        best, weights, improved = sc, trial, True
                        history.append({"weights": dict(weights), "dev_ndcg@5": sc})
                p.service.reranker.weights = weights
            if not improved:
                break
        log["reranker"] = {"start_dev_ndcg@5": start, "best_dev_ndcg@5": best, "weights": weights,
                           "history": history}
        log["reference_dev_ndcg@5"] = {"hybrid_tuned_rrf": rrf_scores[best_k]}
        print("reranker", start, "->", best, weights)
        out = ROOT / "artifacts" / "evaluation" / "tuning_log.json"
        out.write_text(json.dumps(log, indent=1, default=str))
        print("wrote", out.relative_to(ROOT))
        _ = statistics  # keep import for clarity of metric averaging in runner
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
