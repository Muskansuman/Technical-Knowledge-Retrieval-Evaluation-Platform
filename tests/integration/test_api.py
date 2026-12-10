from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient
from helpers import set_manifest

from retrieval_platform.api.main import create_app

ADMIN = {"X-API-Key": "test-admin-key"}


@pytest.fixture
def client(platform):
    platform.settings.admin_api_key = "test-admin-key"
    with TestClient(create_app(platform)) as c:
        yield c


def test_health_ready_stats_metrics(client):
    assert client.get("/health").json() == {"status": "ok"}
    r = client.get("/ready")
    assert r.status_code == 200 and r.json()["ready"]
    stats = client.get("/v1/index/stats").json()
    assert stats["index"]["healthy"] and stats["freshness"]["fresh"]
    client.post("/v1/retrieve", json={"query": "ALM-1007"})
    m = client.get("/metrics").text
    assert 'tkr_retrieval_requests_total{method="hybrid"}' in m and "tkr_retrieval_latency_ms_bucket" in m


def test_retrieve_returns_traceable_evidence(client):
    r = client.post("/v1/retrieve", json={"query": "What can cause intermittent packet loss?", "top_k": 5,
                                          "filters": {"product": "netedge_r500"}, "use_reranking": True})
    assert r.status_code == 200
    body = r.json()
    assert body["request_id"].startswith("req-") and body["retrieval"]["reranked"] is True
    assert 1 <= len(body["results"]) <= 5
    for item in body["results"]:
        assert item["product"] == "netedge_r500" and item["source_uri"] and item["section_key"]
    assert body["latency_ms"]["total"] > 0 and "rerank" in body["latency_ms"]


@pytest.mark.parametrize("payload", [{"query": ""}, {"query": "x", "top_k": 0}, {"query": "x", "method": "magic"},
                                     {"query": "x", "filters": {"owner": "me"}}, {"query": "y" * 600}])
def test_retrieve_validation_errors(client, payload):
    assert client.post("/v1/retrieve", json=payload).status_code == 422


def test_admin_endpoints_require_key(client, platform):
    assert client.delete("/v1/documents/r500-bgp-configuration").status_code == 401
    assert client.post("/v1/ingest", json={}, headers={"X-API-Key": "wrong"}).status_code == 401
    platform.settings.admin_api_key = None
    assert client.post("/v1/ingest", json={}, headers=ADMIN).status_code == 503


def test_ingest_job_reindex_and_delete(client):
    r = client.post("/v1/ingest", json={"document_ids": ["snmp-monitoring-guide"]}, headers=ADMIN)
    assert r.status_code == 202
    job_id = r.json()["job_id"]
    for _ in range(50):
        job = client.get(f"/v1/ingest/{job_id}", headers=ADMIN).json()
        if job["status"] not in ("queued", "running"):
            break
        time.sleep(0.05)
    assert job["status"] == "succeeded" and job["detail"]["summary"]["counts"] == {"unchanged": 1}
    assert client.get("/v1/ingest/job-missing", headers=ADMIN).status_code == 404

    r = client.post("/v1/documents/r500-bgp-configuration/reindex", headers=ADMIN)
    assert r.status_code == 200 and r.json()["result"]["outcome"] == "unchanged"
    assert client.post("/v1/documents/not-a-doc/reindex", headers=ADMIN).status_code == 404

    r = client.delete("/v1/documents/r500-bgp-configuration", headers=ADMIN)
    assert r.status_code == 200 and r.json()["absent"]
    assert client.delete("/v1/documents/r500-bgp-configuration", headers=ADMIN).status_code == 404
    found = client.post("/v1/retrieve", json={"query": "bgp.neighbor remote_as", "top_k": 20}).json()["results"]
    assert all(x["document_id"] != "r500-bgp-configuration" for x in found)


def test_evaluate_endpoint(client):
    r = client.post("/v1/evaluate", json={"config": "keyword", "split": "dev"}, headers=ADMIN)
    assert r.status_code == 200
    body = r.json()
    assert body["metrics"]["n"] > 0 and 0 <= body["metrics"]["ndcg@5"] <= 1


def test_access_groups_come_from_server_side_keys(make_platform, corpus_dir, monkeypatch):
    set_manifest(corpus_dir, "r500-ipsec-vpn-troubleshooting", access_groups=["internal"])
    p = make_platform()
    p.pipeline.run(full_rebuild=True)
    monkeypatch.setenv("TKR_API_KEYS", "noc-key:internal")
    with TestClient(create_app(p)) as c:
        anon = c.post("/v1/retrieve", json={"query": "NO_PROPOSAL_CHOSEN", "top_k": 10}).json()["results"]
        assert all(x["document_id"] != "r500-ipsec-vpn-troubleshooting" for x in anon)
        noc = c.post("/v1/retrieve", json={"query": "NO_PROPOSAL_CHOSEN"}, headers={"X-API-Key": "noc-key"})
        assert noc.json()["results"][0]["document_id"] == "r500-ipsec-vpn-troubleshooting"
        assert c.post("/v1/retrieve", json={"query": "x"}, headers={"X-API-Key": "bogus"}).status_code == 401
