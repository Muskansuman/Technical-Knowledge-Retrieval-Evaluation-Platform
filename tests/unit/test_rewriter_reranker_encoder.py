import numpy as np

from retrieval_platform.common.config import Settings
from retrieval_platform.embeddings.encoder import LSAEncoder
from retrieval_platform.retrieval.query_rewriter import QueryRewriter
from retrieval_platform.retrieval.reranker import FeatureReranker, _proximity


def test_rewriter_keeps_original_first_and_expands():
    rw = QueryRewriter(Settings().glossary())
    v = rw.rewrite("DPD interval")
    assert v[0] == "DPD interval"
    assert any("dead peer detection" in x for x in v[1:])
    assert rw.map_vocabulary("alm 1007 on wifi") == "ALM-1007 on wireless"
    assert rw.rewrite("nothing to expand here") == ["nothing to expand here"]


def test_rewriter_does_not_duplicate_existing_expansion():
    rw = QueryRewriter({"acronyms": {"mtu": "maximum transmission unit"}})
    assert rw.expand_acronyms("MTU maximum transmission unit") == "MTU maximum transmission unit"


def test_proximity_feature():
    assert _proximity({"a", "b"}, ["a", "b", "x"]) == 1.0
    assert _proximity({"a", "b"}, ["a", "x", "x", "b"]) == 0.5
    assert _proximity({"a"}, ["a"]) == 0.0


def test_feature_reranker_prefers_identifier_match():
    rr = FeatureReranker({"ident": 5.0, "prior": 0.1})
    cands = [
        {"vector_id": "1", "text": "generic text about alarms", "index_text": "generic text about alarms",
         "section_path": ["Alarms"], "title": "Ref"},
        {"vector_id": "2", "text": "ALM-1007 raised when CRC errors", "index_text": "ALM-1007 raised when CRC errors",
         "section_path": ["ALM-1007"], "title": "Ref"},
    ]
    out = rr.rerank("what is ALM-1007", cands, {"1": 1.0, "2": 0.5}, {"1": 0.5, "2": 0.5})
    assert out[0][0]["vector_id"] == "2"


def test_lsa_encoder_deterministic_and_normalised(tmp_path):
    texts = ["bgp session flap hold timer", "ospf adjacency exstart mtu", "dhcp pool exhausted lease",
             "wireless roaming rssi", "bgp neighbor remote as"]
    a = LSAEncoder(n_components=3).fit(texts)
    b = LSAEncoder(n_components=3).fit(texts)
    va, vb = a.encode(["bgp hold timer"]), b.encode(["bgp hold timer"])
    assert np.allclose(va, vb) and a.version == b.version
    assert np.allclose(np.linalg.norm(va, axis=1), 1.0, atol=1e-5)
    a.save(tmp_path / "enc.joblib")
    c = LSAEncoder.load(tmp_path / "enc.joblib")
    assert np.allclose(c.encode(["bgp hold timer"]), va)
