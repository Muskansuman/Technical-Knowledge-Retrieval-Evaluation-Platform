import itertools
import math

import numpy as np
import pytest

from retrieval_platform.evaluation.metrics import (all_metrics, dedupe, ndcg_at_k, precision_at_k, recall_at_k,
                                                   reciprocal_rank)
from retrieval_platform.indexing.vector_store import ChromaVectorStore, to_chroma_where
from retrieval_platform.retrieval.filters import InvalidFilterError, allowed, matches, validate_filters
from retrieval_platform.retrieval.fusion import rrf


def test_rrf_scores_match_formula():
    out = dict(rrf([["a", "b", "c"], ["b", "c", "d"]], k=60))
    assert out["b"] == pytest.approx(1 / 62 + 1 / 61)
    assert out["a"] == pytest.approx(1 / 61)
    assert out["d"] == pytest.approx(1 / 63)


def test_rrf_order_ties_and_weights():
    ranked = [i for i, _ in rrf([["a", "b"], ["b", "a"]], k=60)]
    assert ranked == ["a", "b"]  # tie broken deterministically by first list
    ranked = [i for i, _ in rrf([["a", "b"], ["b", "a"]], k=60, weights=[1.0, 2.0])]
    assert ranked[0] == "b"
    with pytest.raises(ValueError):
        rrf([["a"]], weights=[1, 2])


def test_metrics_hand_computed():
    rel = {"x": 2, "y": 1, "z": 1}
    ranking = ["a", "x", "b", "y"]
    assert precision_at_k(ranking, rel, 4) == 0.5
    assert recall_at_k(ranking, rel, 4) == pytest.approx(2 / 3)
    assert reciprocal_rank(ranking, rel) == 0.5
    dcg = 3 / math.log2(3) + 1 / math.log2(5)
    idcg = 3 / 1 + 1 / math.log2(3) + 1 / math.log2(4)
    assert ndcg_at_k(ranking, rel, 4) == pytest.approx(dcg / idcg)
    assert reciprocal_rank(["a", "b"], rel) == 0.0
    m = all_metrics(["x"], {"x": 2})
    assert m["ndcg@1"] == 1.0 and m["precision@5"] == 0.2 and m["hit@1"] == 1.0
    assert dedupe(["a", "b", "a", "c"]) == ["a", "b", "c"]


def test_validate_filters():
    assert validate_filters({"product": "p", "version": ["1", "2"], "document_type": ""}) == \
        {"product": "p", "version": ["1", "2"]}
    with pytest.raises(InvalidFilterError):
        validate_filters({"owner": "x"})
    with pytest.raises(InvalidFilterError):
        validate_filters({"product": 3})


def test_filters_agree_between_python_and_chroma():
    """The keyword path (matches) and vector path (Chroma where) must select the same chunks."""
    rows = [{"document_id": f"d{i}", "product": p, "version": v, "document_type": t}
            for i, (p, v, t) in enumerate(itertools.product(["a", "b"], ["1.2", "2.0"], ["guide", "ref"]))]
    store = ChromaVectorStore(None, "filter-consistency")
    vecs = np.eye(len(rows), dtype=np.float32)
    store.add([r["document_id"] for r in rows], vecs, rows)
    cases = [{"product": "a"}, {"version": ["1.2"]}, {"product": "b", "version": "2.0"},
             {"product": ["a", "b"], "document_type": "ref"}, {"document_id": "d3"}]
    for f in cases:
        expected = {r["document_id"] for r in rows if matches(r, f)}
        got = set(store.col.get(where=to_chroma_where(f), include=[])["ids"])
        assert got == expected, f


def test_allowed_groups():
    assert allowed(["public"], ["public"]) and not allowed(["internal"], ["public"])
