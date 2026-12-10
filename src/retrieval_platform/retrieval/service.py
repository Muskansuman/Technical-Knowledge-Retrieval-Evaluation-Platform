"""Retrieval service: validation -> (rewrite) -> vector + BM25 -> RRF -> visibility/ACL -> (rerank) -> evidence."""
from __future__ import annotations

import time
import unicodedata
import uuid
from contextlib import contextmanager

import numpy as np

from ..indexing.index_manager import IndexManager
from ..observability.logging import get_logger, query_fingerprint
from ..observability.metrics import REGISTRY
from .evidence import package
from .filters import allowed, matches, validate_filters
from .fusion import rrf
from .lexical import keyword_search
from .query_rewriter import QueryRewriter
from .reranker import make_reranker
from .semantic import embed_query, semantic_search

METHODS = ("semantic", "keyword", "hybrid")
log = get_logger("retrieval")


class QueryValidationError(ValueError):
    pass


def validate_query(query: str, max_chars: int = 512) -> str:
    if not isinstance(query, str):
        raise QueryValidationError("query must be a string")
    q = "".join(ch for ch in unicodedata.normalize("NFKC", query) if unicodedata.category(ch)[0] != "C" or ch == " ")
    q = " ".join(q.split())
    if not q:
        raise QueryValidationError("query is empty")
    if len(q) > max_chars:
        raise QueryValidationError(f"query longer than {max_chars} characters")
    return q


class RetrievalService:
    def __init__(self, index: IndexManager, cfg: dict, glossary: dict, *, log_queries: bool = False):
        self.index = index
        self.cfg = cfg
        self.rewriter = QueryRewriter(glossary)
        self.reranker = make_reranker(cfg.get("reranker", {}))
        self.log_queries = log_queries

    def retrieve(self, query: str, *, top_k: int = 5, filters: dict | None = None, method: str = "hybrid",
                 use_query_rewriting: bool = False, use_reranking: bool = False,
                 caller_groups: list[str] | tuple[str, ...] = ("public",), candidate_k: int | None = None,
                 debug: bool = False) -> dict:
        t_start = time.perf_counter()
        timings: dict[str, float] = {}

        @contextmanager
        def stage(name):
            t = time.perf_counter()
            yield
            timings[name] = timings.get(name, 0.0) + (time.perf_counter() - t) * 1000

        if method not in METHODS:
            raise QueryValidationError(f"method must be one of {METHODS}")
        q = validate_query(query, self.cfg.get("max_query_chars", 512))
        filters = validate_filters(filters)
        top_k = max(1, min(int(top_k), self.cfg.get("max_top_k", 50)))
        candidate_k = candidate_k or self.cfg.get("candidate_k", 30)
        request_id = f"req-{uuid.uuid4().hex[:12]}"

        with stage("rewrite"):
            variants = self.rewriter.rewrite(q) if use_query_rewriting else [q]
        lists, weights = [], []
        qvecs: dict[str, np.ndarray] = {}
        dense_scores: dict[str, float] = {}
        for vi, v in enumerate(variants):
            w = 1.0 if vi == 0 else float(self.cfg.get("rewrite_weight", 0.5))
            if method in ("semantic", "hybrid"):
                with stage("embedding"):
                    qvecs[v] = embed_query(self.index, v)
                with stage("vector_search"):
                    res = semantic_search(self.index, qvecs[v], candidate_k, filters)
                if vi == 0:
                    dense_scores = dict(res)
                lists.append([i for i, _ in res]); weights.append(w * float(self.cfg.get("semantic_weight", 1.0)))
            if method in ("keyword", "hybrid"):
                with stage("keyword_search"):
                    res = keyword_search(self.index, v, candidate_k, filters)
                lists.append([i for i, _ in res]); weights.append(w * float(self.cfg.get("keyword_weight", 1.0)))

        with stage("fusion"):
            if len(lists) == 1:
                fused = [(i, 1.0 / (r + 1)) for r, i in enumerate(lists[0])]
            else:
                fused = rrf(lists, k=int(self.cfg.get("rrf_k", 60)), weights=weights)
            fused = fused[:candidate_k]

        with stage("visibility_filter"):
            ids = [i for i, _ in fused]
            rows = {r["vector_id"]: r for r in self.index.store.active_chunks(ids)}
            doc_ids = sorted({r["document_id"] for r in rows.values()})
            docs = {d["document_id"]: d for d in self.index.store.documents("active") if d["document_id"] in doc_ids}
            candidates, cand_scores = [], []
            for vid, s in fused:
                r = rows.get(vid)  # None => staged/retired/orphan: never returned
                if r is None or r["document_id"] not in docs:
                    continue
                if not allowed(docs[r["document_id"]]["access_groups"], list(caller_groups)):
                    continue
                if not matches(r, filters):
                    continue
                r = {**r, "title": docs[r["document_id"]]["title"]}
                candidates.append(r); cand_scores.append(s)

        reranked = False
        if use_reranking and candidates:
            with stage("rerank"):
                ref_q = " ".join(variants) if use_query_rewriting else q
                bm25_scores = self.index.bm25.score_texts(ref_q, [c["vector_id"] for c in candidates])
                if q not in qvecs:
                    qvecs[q] = embed_query(self.index, q)
                missing = [c["vector_id"] for c in candidates if c["vector_id"] not in dense_scores]
                if missing:
                    emb = self.index.vectors.col.get(ids=missing, include=["embeddings"])
                    for vid, e in zip(emb["ids"], emb["embeddings"]):
                        dense_scores[vid] = float(np.dot(qvecs[q], np.asarray(e, dtype=np.float32)))
                ordered = self.reranker.rerank(ref_q, candidates, bm25_scores, dense_scores)
                candidates = [c for c, _ in ordered]
                cand_scores = [s for _, s in ordered]
                reranked = True

        results = []
        for c, s in zip(candidates, cand_scores):
            ev = package(c, docs.get(c["document_id"]), len(results) + 1, s, method, reranked)
            if ev:
                results.append(ev)
            if len(results) >= top_k and not debug:
                break
        ranked_all = results
        results = results[:top_k]
        total_ms = (time.perf_counter() - t_start) * 1000
        timings = {k: round(v, 3) for k, v in timings.items()}
        REGISTRY.observe_request(method, total_ms, timings, len(results), len(candidates))
        log.info("retrieve", extra={"extra": {
            "request_id": request_id, "query_fp": query_fingerprint(q), "query_chars": len(q),
            **({"query": q} if self.log_queries else {}),
            "method": method, "rewrite": use_query_rewriting, "rerank": reranked, "filters": sorted(filters),
            "candidates": len(candidates), "results": len(results), "latency_ms": round(total_ms, 3)}})
        out = {
            "request_id": request_id,
            "query": q,
            "results": results,
            "retrieval": {"method": method, "reranked": reranked, "query_rewriting": use_query_rewriting,
                          "query_variants": variants, "candidates": len(candidates), "filters": filters,
                          "encoder_version": self.index.encoder_version,
                          "reranker": getattr(self.reranker, "name", None) if reranked else None},
            "latency_ms": {"total": round(total_ms, 3), **timings},
        }
        if debug:
            out["ranked_all"] = ranked_all
        return out
