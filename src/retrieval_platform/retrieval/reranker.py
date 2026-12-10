"""Rerankers.

- CrossEncoderReranker: a Sentence Transformers cross-encoder
  (default 'cross-encoder/ms-marco-MiniLM-L-6-v2'); requires model weights.
- FeatureReranker: an offline, deterministic reranker that scores each
  query-chunk pair with interpretable features and a linear model:
      bm25      BM25 score of the chunk (normalised within the candidate set)
      dense     cosine similarity from the embedding encoder
      coverage  share of distinct query terms present in the chunk
      heading   share of query terms present in the title/section heading
      ident     1 if an identifier in the query (ALM-1007, %PM-4-ERR_DISABLE...) appears verbatim
      proximity how tightly the matched query terms cluster in the chunk
      prior     1/rank from the first-stage fused list
  Weights live in configs/retrieval.yaml and were tuned on the DEV split only
  (scripts/tune_reranker.py). This is the reranker used for the measured
  results because cross-encoder weights could not be downloaded in the build
  environment.
"""
from __future__ import annotations

import numpy as np

from ..common.text import extract_identifiers, tokenize

FEATURES = ("bm25", "dense", "coverage", "heading", "ident", "proximity", "prior")


def _proximity(q_terms: set[str], tokens: list[str]) -> float:
    pos = [i for i, t in enumerate(tokens) if t in q_terms]
    found = {tokens[i] for i in pos}
    if len(found) < 2:
        return 0.0
    # smallest window containing all distinct matched terms
    need, best, have, left = len(found), len(tokens), {}, 0
    for right in pos:
        have[tokens[right]] = have.get(tokens[right], 0) + 1
        while len(have) == need:
            best = min(best, right - pos[left] + 1)
            t = tokens[pos[left]]
            have[t] -= 1
            if have[t] == 0:
                del have[t]
            left += 1
    return need / best


class FeatureReranker:
    name = "feature"

    def __init__(self, weights: dict[str, float]):
        self.weights = {f: float(weights.get(f, 0.0)) for f in FEATURES}

    def features(self, query: str, candidates: list[dict], bm25_scores: dict[str, float],
                 dense_scores: dict[str, float]) -> np.ndarray:
        q_terms = set(tokenize(query))
        idents = [i.lower() for i in extract_identifiers(query)]
        max_b = max([bm25_scores.get(c["vector_id"], 0.0) for c in candidates] + [1e-9])
        rows = []
        for rank, c in enumerate(candidates, start=1):
            toks = tokenize(c["text"])
            head = set(tokenize(" ".join(c["section_path"]) + " " + c.get("title", "")))
            tokset = set(toks)
            text_l = c["index_text"].lower()
            rows.append([
                bm25_scores.get(c["vector_id"], 0.0) / max_b,
                max(0.0, dense_scores.get(c["vector_id"], 0.0)),
                len(q_terms & tokset) / max(1, len(q_terms)),
                len(q_terms & head) / max(1, len(q_terms)),
                1.0 if idents and any(i in text_l for i in idents) else 0.0,
                _proximity(q_terms, toks),
                1.0 / rank,
            ])
        return np.asarray(rows, dtype=np.float64)

    def score(self, feats: np.ndarray) -> np.ndarray:
        w = np.array([self.weights[f] for f in FEATURES])
        return feats @ w

    def rerank(self, query: str, candidates: list[dict], bm25_scores: dict[str, float],
               dense_scores: dict[str, float]) -> list[tuple[dict, float]]:
        if not candidates:
            return []
        s = self.score(self.features(query, candidates, bm25_scores, dense_scores))
        order = np.argsort(-s, kind="stable")
        return [(candidates[i], float(s[i])) for i in order]


class CrossEncoderReranker:
    name = "cross-encoder"

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2", device: str = "cpu"):
        from sentence_transformers import CrossEncoder

        self.model = CrossEncoder(model_name, device=device)

    def rerank(self, query: str, candidates: list[dict], bm25_scores=None, dense_scores=None):
        if not candidates:
            return []
        s = self.model.predict([(query, c["index_text"]) for c in candidates], show_progress_bar=False)
        order = np.argsort(-np.asarray(s), kind="stable")
        return [(candidates[i], float(s[i])) for i in order]


def make_reranker(cfg: dict):
    backend = cfg.get("backend", "feature")
    if backend == "feature":
        return FeatureReranker(cfg.get("feature_weights", {}))
    if backend == "cross-encoder":
        return CrossEncoderReranker(cfg.get("cross_encoder_model", "cross-encoder/ms-marco-MiniLM-L-6-v2"))
    raise ValueError(f"unknown reranker backend {backend}")
