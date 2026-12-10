"""Update, deletion, stale/duplicate events, failure injection and concurrency."""
from __future__ import annotations

import threading

from helpers import BGP_DOC, FaultSwitch, edit_bgp, remove_from_manifest

from retrieval_platform.indexing.index_manager import IndexManager, InjectedFault
from retrieval_platform.observability.health import freshness

Q = "default BGP keepalive interval"


def _bgp_texts(p):
    out = p.service.retrieve(Q, top_k=10, filters={"document_id": BGP_DOC}, method="keyword")
    return " ".join(r["text"] for r in out["results"]), out["results"]


def test_changed_document_replaces_old_chunks(platform, corpus_dir):
    assert "keepalive interval is 30 seconds" in _bgp_texts(platform)[0]
    edit_bgp(corpus_dir, "20", "2026-08-01")
    assert freshness(platform.index, platform.connector)["stale"] == [BGP_DOC]
    rep = platform.pipeline.run()
    res = {r["document_id"]: r for r in rep.results}
    assert res[BGP_DOC]["outcome"] == "updated" and res[BGP_DOC]["generation"] == 2
    assert sum(r["outcome"] == "unchanged" for r in rep.results) == len(rep.results) - 1
    text, results = _bgp_texts(platform)
    assert "keepalive interval is 20 seconds" in text and "keepalive interval is 30 seconds" not in text
    assert {r["index_generation"] for r in results} == {2}
    h = platform.index.health()
    assert h["healthy"] and h["staged_or_retired_rows"] == 0
    assert freshness(platform.index, platform.connector)["fresh"]


def test_older_event_after_newer_is_skipped(platform, corpus_dir):
    edit_bgp(corpus_dir, "20", "2026-08-01")
    platform.pipeline.run()
    edit_bgp(corpus_dir, "45", "2026-01-01")  # out-of-order: older timestamp, different content
    rep = platform.pipeline.run(document_ids=[BGP_DOC])
    assert rep.results[0]["outcome"] == "skipped_stale_event"
    assert "keepalive interval is 20 seconds" in _bgp_texts(platform)[0]


def test_duplicate_event_is_noop(platform):
    gen_before = platform.index.store.get_document(BGP_DOC)["generation"]
    for _ in range(3):
        rep = platform.pipeline.run(document_ids=[BGP_DOC])
        assert rep.results[0]["outcome"] == "unchanged"
    assert platform.index.store.get_document(BGP_DOC)["generation"] == gen_before


def test_delete_removes_all_representations(platform):
    out = platform.index.delete_document(BGP_DOC)
    assert out["outcome"] == "deleted" and out["absent"] and out["chunks_removed"] > 0
    assert out["remaining"] == {"metadata": 0, "keyword": 0, "vector": 0}
    res = platform.service.retrieve("bgp.neighbor remote_as update_source", top_k=20)
    assert all(r["document_id"] != BGP_DOC for r in res["results"])
    tomb = platform.index.store.get_document(BGP_DOC)
    assert tomb["status"] == "deleted" and tomb["content_hash"] is None and tomb["title"] is None
    assert platform.index.delete_document(BGP_DOC)["outcome"] == "not_found"
    assert platform.index.health()["healthy"]


def test_source_removed_from_manifest_is_reported(platform, corpus_dir):
    remove_from_manifest(corpus_dir, BGP_DOC)
    assert freshness(platform.index, platform.connector)["removed_from_source"] == [BGP_DOC]


def _assert_old_version_intact(p):
    text, results = _bgp_texts(p)
    assert "keepalive interval is 30 seconds" in text and "keepalive interval is 20 seconds" not in text
    assert {r["index_generation"] for r in results} == {1}


def test_failures_during_update_keep_previous_version(make_platform, corpus_dir):
    faults = FaultSwitch()
    p = make_platform(fault_hook=faults)
    p.pipeline.run(full_rebuild=True)
    edit_bgp(corpus_dir, "20", "2026-08-01")
    for stage in ("after_stage", "before_vector_write", "after_vector_write"):
        faults.arm(stage)
        rep = p.pipeline.run(document_ids=[BGP_DOC])
        assert rep.results[0]["outcome"] == "failed" and stage in rep.results[0]["error"]
        _assert_old_version_intact(p)
        h = p.index.health()
        assert h["healthy"] and h["staged_or_retired_rows"] == 0, (stage, h)
    rep = p.pipeline.run(document_ids=[BGP_DOC])  # retry after the dependency recovers
    assert rep.results[0]["outcome"] == "updated"
    assert "keepalive interval is 20 seconds" in _bgp_texts(p)[0]
    assert faults.fired == ["after_stage", "before_vector_write", "after_vector_write"]


def test_crash_after_switch_is_recovered_on_restart(make_platform, corpus_dir, tmp_path):
    faults = FaultSwitch()
    p = make_platform(fault_hook=faults)
    p.pipeline.run(full_rebuild=True)
    edit_bgp(corpus_dir, "20", "2026-08-01")
    faults.arm("after_switch")
    try:
        p.pipeline.run(document_ids=[BGP_DOC])
    except InjectedFault:
        pass
    # Retired rows and vectors are left behind but never served.
    assert p.index.health()["staged_or_retired_rows"] > 0
    text, results = _bgp_texts(p)
    assert {r["index_generation"] for r in results} == {2} and "keepalive interval is 30 seconds" not in text
    # "Restart": a new manager over the same directory runs recover().
    p2 = IndexManager(p.index.index_dir, p.index.chunker, p.index.embedding_cfg)
    h = p2.health()
    assert h["staged_or_retired_rows"] == 0 and h["orphan_vectors"] == 0 and h["healthy"]


def test_vector_delete_failure_is_contained_and_repaired(make_platform):
    faults = FaultSwitch()
    p = make_platform(fault_hook=faults)
    p.pipeline.run(full_rebuild=True)
    faults.arm("delete_vectors")
    out = p.index.delete_document(BGP_DOC)
    assert out["outcome"] == "deleted_pending_vector_cleanup" and out["remaining"]["vector"] > 0
    res = p.service.retrieve("bgp.neighbor remote_as", top_k=20, method="semantic")
    assert all(r["document_id"] != BGP_DOC for r in res["results"])  # orphans never served
    assert p.index.health()["orphan_vectors"] > 0
    assert p.index.recover()["removed_orphan_vectors"] > 0
    assert p.index.health()["healthy"]


def test_concurrent_retrieval_never_sees_mixed_versions(platform, corpus_dir):
    stop = threading.Event()
    errors: list[str] = []

    def reader():
        while not stop.is_set():
            out = platform.service.retrieve(Q, top_k=10, filters={"document_id": BGP_DOC}, method="hybrid")
            gens = {r["index_generation"] for r in out["results"]}
            if len(gens) > 1:
                errors.append(f"mixed generations {gens}")
            if not out["results"]:
                errors.append("document temporarily invisible")

    threads = [threading.Thread(target=reader) for _ in range(3)]
    for t in threads:
        t.start()
    try:
        for i in range(8):
            edit_bgp(corpus_dir, str(21 + i), f"2026-08-{i + 1:02d}")
            assert platform.pipeline.run(document_ids=[BGP_DOC]).results[0]["outcome"] == "updated"
    finally:
        stop.set()
        for t in threads:
            t.join()
    assert not errors, errors[:3]
    assert platform.index.store.get_document(BGP_DOC)["generation"] == 9
