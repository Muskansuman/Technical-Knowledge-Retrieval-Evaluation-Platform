# API

Start: `TKR_AUTO_INGEST=true TKR_ADMIN_API_KEY=<local key> uvicorn retrieval_platform.api.main:app`
(with `src` on `PYTHONPATH` or the package installed). Interactive docs at `/docs`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | – | liveness |
| GET | `/ready` | – | metadata store, vector store, encoder, keyword index (503 if not ready) |
| POST | `/v1/retrieve` | optional `X-API-Key` | retrieve and package evidence |
| POST | `/v1/ingest` | admin | submit ingestion job (202 + `job_id`) |
| GET | `/v1/ingest/{job_id}` | admin | job status and per-document outcomes |
| POST | `/v1/documents/{id}/reindex` | admin | reprocess one approved source |
| DELETE | `/v1/documents/{id}` | admin | remove all indexed representations, with verification |
| POST | `/v1/evaluate` | admin | run one configuration on the golden set |
| GET | `/v1/index/stats` | – | index health + freshness |
| GET | `/metrics` | – | Prometheus text format |

Admin endpoints return 503 when `TKR_ADMIN_API_KEY` is unset. Retrieval callers without a
key get the `public` group; keys in `TKR_API_KEYS` (`key:groupA,groupB;...`) add groups.
Groups are never read from a client-supplied header.

## Example (recorded against the running service)

```bash
curl -s -X POST localhost:8000/v1/retrieve -H 'content-type: application/json' \
  -d '{"query":"What can cause intermittent packet loss?","top_k":2,
       "filters":{"product":"netedge_r500","version":"2.0"}}'
```

```json
{
  "request_id": "req-779815aae6c4",
  "query": "What can cause intermittent packet loss?",
  "results": [
    {
      "rank": 1,
      "chunk_id": "r500-packet-loss-troubleshooting:overview:chunk-000",
      "document_id": "r500-packet-loss-troubleshooting",
      "title": "NetEdge R500 Packet Loss Troubleshooting Guide",
      "section": "Overview",
      "section_key": "r500-packet-loss-troubleshooting#overview",
      "page": 1, "char_start": 0, "char_end": 375,
      "text": "Overview\nPacket loss shows up as slow applications, choppy voice, ...",
      "source_uri": "sample_docs/r500-packet-loss-troubleshooting.pdf",
      "product": "netedge_r500", "document_version": "2.0", "document_updated_at": "2026-04-22",
      "index_generation": 1, "score": 0.032266, "retrieval_method": "hybrid", "reranked": false
    },
    { "rank": 2, "section": "Physical Layer Checks", "...": "..." }
  ],
  "retrieval": {"method": "hybrid", "reranked": false, "query_rewriting": false, "candidates": 30,
                "filters": {"product": "netedge_r500", "version": "2.0"},
                "encoder_version": "lsa-96d-c6f0683c2a08", "reranker": null},
  "latency_ms": {"total": 14.135, "embedding": 2.88, "vector_search": 9.197, "keyword_search": 0.484,
                 "fusion": 0.042, "visibility_filter": 1.364, "rewrite": 0.002}
}
```

(First request after start-up; warm requests are 4–5 ms, see the README results.)
Validation errors (empty or >512-char query, unknown filter field, bad `method`, `top_k`
outside 1–50) return 422.
