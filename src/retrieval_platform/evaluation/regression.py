"""Compare an evaluation run with an approved baseline and flag quality regressions."""
from __future__ import annotations


def compare(current: dict, baseline: dict, thresholds: dict[str, float], split: str = "test") -> dict:
    """thresholds: metric -> maximum allowed absolute drop (e.g. {'ndcg@5': 0.02})."""
    cur, base = current["by_split"][split], baseline["by_split"][split]
    checks, failed = [], False
    for metric, max_drop in thresholds.items():
        delta = round(cur[metric] - base[metric], 4)
        ok = delta >= -max_drop
        failed |= not ok
        checks.append({"metric": metric, "baseline": base[metric], "current": cur[metric], "delta": delta,
                       "max_drop": max_drop, "ok": ok})
    base_q = {r["query_id"]: r for r in baseline.get("per_query", [])}
    changed = []
    for r in current.get("per_query", []):
        b = base_q.get(r["query_id"])
        if b is None or r["split"] != split:
            continue
        d = round(r["metrics"]["ndcg@5"] - b["metrics"]["ndcg@5"], 4)
        if d != 0:
            changed.append({"query_id": r["query_id"], "query": r["query"], "ndcg@5_delta": d,
                            "baseline_ranking": b["ranking"][:5], "current_ranking": r["ranking"][:5]})
    changed.sort(key=lambda x: x["ndcg@5_delta"])
    return {"passed": not failed, "split": split, "checks": checks, "changed_queries": changed}
