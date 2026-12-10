"""Ranking metrics over a ranked list of unit ids and graded relevance labels.

Conventions (docs/evaluation_methodology.md):
- An item is relevant if its grade >= 1. Grades: 2 = directly answers, 1 = partially relevant.
- Precision@K divides by K (not by the number retrieved), so short result lists are penalised.
- Recall@K divides by the number of labelled relevant items.
- MRR@K uses the first relevant item within the top K; 0 if none.
- nDCG@K uses gain 2^grade - 1 and discount 1/log2(rank + 1); the ideal ranking
  is all labelled items sorted by grade.
"""
from __future__ import annotations

import math


def precision_at_k(ranking: list[str], rel: dict[str, int], k: int) -> float:
    return sum(1 for x in ranking[:k] if rel.get(x, 0) > 0) / k


def recall_at_k(ranking: list[str], rel: dict[str, int], k: int) -> float:
    n_rel = sum(1 for g in rel.values() if g > 0)
    if n_rel == 0:
        return 0.0
    return sum(1 for x in ranking[:k] if rel.get(x, 0) > 0) / n_rel


def reciprocal_rank(ranking: list[str], rel: dict[str, int], k: int | None = None) -> float:
    for i, x in enumerate(ranking[:k] if k else ranking, start=1):
        if rel.get(x, 0) > 0:
            return 1.0 / i
    return 0.0


def hit_at_k(ranking: list[str], rel: dict[str, int], k: int) -> float:
    return 1.0 if any(rel.get(x, 0) > 0 for x in ranking[:k]) else 0.0


def dcg(grades: list[int]) -> float:
    return sum((2 ** g - 1) / math.log2(i + 1) for i, g in enumerate(grades, start=1))


def ndcg_at_k(ranking: list[str], rel: dict[str, int], k: int) -> float:
    ideal = dcg(sorted((g for g in rel.values() if g > 0), reverse=True)[:k])
    if ideal == 0:
        return 0.0
    return dcg([rel.get(x, 0) for x in ranking[:k]]) / ideal


def dedupe(items: list[str]) -> list[str]:
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def all_metrics(ranking: list[str], rel: dict[str, int], ks=(1, 3, 5, 10)) -> dict[str, float]:
    m = {}
    for k in ks:
        m[f"precision@{k}"] = precision_at_k(ranking, rel, k)
        m[f"recall@{k}"] = recall_at_k(ranking, rel, k)
        m[f"ndcg@{k}"] = ndcg_at_k(ranking, rel, k)
        m[f"hit@{k}"] = hit_at_k(ranking, rel, k)
    m["mrr@10"] = reciprocal_rank(ranking, rel, 10)
    return m
