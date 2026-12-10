"""Evaluation runner: executes a retrieval configuration over the golden set.

Relevance unit = section (document_id#section-slug). Each retrieved chunk is
expanded to the sections it substantially covers (one for structure chunks,
possibly two for fixed windows that straddle a boundary), then de-duplicated
in rank order. Chunking strategies are therefore compared on the same units.
"""
from __future__ import annotations

import statistics
import time
from dataclasses import dataclass

from ..retrieval.service import RetrievalService
from .dataset import GoldenQuery
from .metrics import all_metrics, dedupe

SLICE_FIELDS = ("category", "query_form", "difficulty", "has_acronym", "doc_family")


@dataclass
class RunConfig:
    name: str
    method: str = "hybrid"
    use_query_rewriting: bool = False
    use_reranking: bool = False

    def as_dict(self) -> dict:
        return dict(self.__dict__)


EXPERIMENTS = [
    RunConfig("semantic", "semantic"),
    RunConfig("keyword", "keyword"),
    RunConfig("hybrid", "hybrid"),
    RunConfig("hybrid+rewrite", "hybrid", use_query_rewriting=True),
    RunConfig("hybrid+rerank", "hybrid", use_reranking=True),
    RunConfig("hybrid+rewrite+rerank", "hybrid", use_query_rewriting=True, use_reranking=True),
]


def _pct(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    i = min(len(xs) - 1, max(0, int(round(p / 100 * (len(xs) - 1)))))
    return xs[i]


def _mean_metrics(rows: list[dict]) -> dict[str, float]:
    if not rows:
        return {}
    keys = rows[0]["metrics"].keys()
    return {k: round(statistics.fmean(r["metrics"][k] for r in rows), 4) for k in keys}


def run(service: RetrievalService, queries: list[GoldenQuery], cfg: RunConfig, *, depth: int = 20,
        splits: tuple[str, ...] = ("dev", "test"), warmup: bool = True, repeats: int = 1) -> dict:
    qs = [q for q in queries if q.split in splits]
    if warmup and qs:
        service.retrieve(qs[0].query, top_k=depth, method=cfg.method,
                         use_query_rewriting=cfg.use_query_rewriting, use_reranking=cfg.use_reranking)
    per_query, latencies, stage_lat = [], [], {}
    for q in qs:
        best = None
        for _ in range(repeats):  # repeat to reduce timing noise; ranking is deterministic
            t = time.perf_counter()
            out = service.retrieve(q.query, top_k=depth, filters=q.filters or None, method=cfg.method,
                                   use_query_rewriting=cfg.use_query_rewriting, use_reranking=cfg.use_reranking)
            wall = (time.perf_counter() - t) * 1000
            if best is None or wall < best[1]:
                best = (out, wall)
        out, wall = best
        latencies.append(out["latency_ms"]["total"])
        for s, v in out["latency_ms"].items():
            if s != "total":
                stage_lat.setdefault(s, []).append(v)
        ranking = dedupe([k for r in out["results"] for k in r["section_keys"]])
        per_query.append({
            "query_id": q.query_id, "query": q.query, "split": q.split,
            **{f: getattr(q, f) for f in SLICE_FIELDS},
            "metrics": all_metrics(ranking, q.relevant),
            "ranking": ranking[:10],
            "relevant": q.relevant,
            "empty": len(out["results"]) == 0,
            "latency_ms": out["latency_ms"]["total"],
        })
    result = {"config": cfg.as_dict(), "n_queries": len(per_query), "per_query": per_query, "by_split": {},
              "slices": {}}
    for sp in splits:
        rows = [r for r in per_query if r["split"] == sp]
        result["by_split"][sp] = {"n": len(rows), **_mean_metrics(rows),
                                  "empty_result_rate": round(sum(r["empty"] for r in rows) / max(1, len(rows)), 4)}
    for f in SLICE_FIELDS:
        groups: dict[str, list] = {}
        for r in per_query:
            if r["split"] == "test":
                groups.setdefault(str(r[f]), []).append(r)
        result["slices"][f] = {g: {"n": len(rs), **{k: v for k, v in _mean_metrics(rs).items()
                                                      if k in ("recall@5", "mrr@10", "ndcg@5", "precision@5")}}
                               for g, rs in sorted(groups.items())}
    result["latency_ms"] = {"p50": round(_pct(latencies, 50), 2), "p95": round(_pct(latencies, 95), 2),
                            "mean": round(statistics.fmean(latencies), 2) if latencies else 0.0,
                            "stages_p50": {s: round(_pct(v, 50), 3) for s, v in sorted(stage_lat.items())}}
    return result
