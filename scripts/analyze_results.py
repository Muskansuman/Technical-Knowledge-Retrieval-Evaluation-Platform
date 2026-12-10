"""Statistical comparison of evaluation runs (test split).

Reads artifacts/evaluation/latest.json and writes artifacts/reports/analysis.json:
  - paired differences in nDCG@5 / MRR@10 / Recall@5 between configurations,
    with 95% paired-bootstrap confidence intervals (10,000 resamples, fixed seed)
    and per-query win/tie/loss counts
  - structure vs fixed chunking for every configuration
  - dev-vs-test gap for tuned components (overfitting check)
  - test queries the default configuration does not fully solve
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
METRICS = ("ndcg@5", "mrr@10", "recall@5")


def per_query(res: dict, split: str, metric: str) -> dict[str, float]:
    return {q["query_id"]: q["metrics"][metric] for q in res["per_query"] if q["split"] == split}


def paired(a: dict, b: dict, *, n_boot: int = 10_000, seed: int = 7) -> dict:
    """Mean of (b - a) over shared queries with a percentile bootstrap CI."""
    ids = sorted(set(a) & set(b))
    d = np.array([b[i] - a[i] for i in ids])
    rng = np.random.default_rng(seed)
    boots = d[rng.integers(0, len(d), size=(n_boot, len(d)))].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"n": len(ids), "mean_delta": round(float(d.mean()), 4), "ci95": [round(float(lo), 4), round(float(hi), 4)],
            "wins": int((d > 1e-9).sum()), "losses": int((d < -1e-9).sum()), "ties": int((np.abs(d) <= 1e-9).sum()),
            "significant": bool(lo > 0 or hi < 0)}


def main() -> None:
    run = json.loads((ROOT / "artifacts" / "evaluation" / "latest.json").read_text())
    R = run["results"]
    out = {"dataset_version": run["dataset_version"], "run_at": run["run_at"], "split": "test",
           "vs_hybrid": {}, "structure_vs_fixed": {}, "dev_test_gap": {}, "unsolved_queries": []}
    for ch in R:
        ref = R[ch]["configs"]["hybrid"]
        out["vs_hybrid"][ch] = {}
        for name, res in R[ch]["configs"].items():
            if name == "hybrid":
                continue
            out["vs_hybrid"][ch][name] = {m: paired(per_query(ref, "test", m), per_query(res, "test", m))
                                          for m in METRICS}
    if "fixed" in R and "structure" in R:
        for name in R["structure"]["configs"]:
            out["structure_vs_fixed"][name] = {
                m: paired(per_query(R["fixed"]["configs"][name], "test", m),
                          per_query(R["structure"]["configs"][name], "test", m)) for m in METRICS}
    for ch in R:
        out["dev_test_gap"][ch] = {
            name: {"dev_ndcg@5": res["by_split"]["dev"]["ndcg@5"], "test_ndcg@5": res["by_split"]["test"]["ndcg@5"]}
            for name, res in R[ch]["configs"].items()}
    default = R["structure"]["configs"]["hybrid"]
    for q in default["per_query"]:
        if q["split"] == "test" and (q["metrics"]["recall@5"] < 1 or q["metrics"]["mrr@10"] < 1):
            out["unsolved_queries"].append({
                "query_id": q["query_id"], "query": q["query"], "difficulty": q["difficulty"],
                "recall@5": round(q["metrics"]["recall@5"], 3), "mrr@10": round(q["metrics"]["mrr@10"], 3),
                "missed": [k for k, g in q["relevant"].items() if k not in q["ranking"][:5]],
                "top3": q["ranking"][:3]})
    out["unsolved_queries"].sort(key=lambda x: (x["mrr@10"], x["recall@5"]))
    dest = ROOT / "artifacts" / "reports" / "analysis.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1))
    for ch, comps in out["vs_hybrid"].items():
        for name, ms in comps.items():
            m = ms["ndcg@5"]
            print(f"{ch:9s} {name:22s} vs hybrid  dNDCG@5={m['mean_delta']:+.4f} CI{m['ci95']} "
                  f"W/L/T={m['wins']}/{m['losses']}/{m['ties']} {'*' if m['significant'] else ''}")
    for name, ms in out["structure_vs_fixed"].items():
        m = ms["ndcg@5"]
        print(f"structure-fixed {name:22s} dNDCG@5={m['mean_delta']:+.4f} CI{m['ci95']} "
              f"W/L/T={m['wins']}/{m['losses']}/{m['ties']} {'*' if m['significant'] else ''}")
    print(f"unsolved test queries for structure/hybrid: {len(out['unsolved_queries'])}")


if __name__ == "__main__":
    main()
