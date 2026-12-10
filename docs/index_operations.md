# Index operations

## Update protocol

1. **Change detection:** source hash, `updated_at`, chunker version and encoder version are
   compared with the indexed record. Same → `unchanged` (duplicate events are no-ops).
   Incoming `updated_at` older than indexed → `skipped_stale_event`.
2. **Stage:** new chunks are inserted with `status='staged'`, generation g+1.
3. **Vectors:** embedded and written to Chroma as `<chunk_id>@g<g+1>`; the BM25 snapshot is
   rebuilt to include the staged rows (not yet visible).
4. **Switch:** one SQLite transaction marks the old generation `retired`, the new one
   `active`, and updates the document row.
5. **Cleanup:** retired vectors and rows are deleted; BM25 rebuilt from active rows.

Failure in 2–3 → staged data removed, previous generation keeps serving, outcome `failed`
(retry is safe). Crash between 4 and 5 → leftovers are invisible and removed by
`IndexManager.recover()`, which runs on every start (`scripts/inspect_index.py --recover`
runs it on demand).

## Deletion

`DELETE /v1/documents/{id}` (admin key): rows removed and document tomb-stoned in one
transaction, BM25 rebuilt, vectors deleted, then `verify_absent` checks the metadata, vector
and keyword stores. If the vector delete fails the outcome is
`deleted_pending_vector_cleanup`; the content is already unretrievable and `recover()`
removes the orphans.

## Freshness

`GET /v1/index/stats` → `freshness`: `stale` (hash differs), `missing` (approved but not
indexed), `removed_from_source` (indexed but no longer approved: needs an authorized delete;
the service never deletes on its own), `index_age_seconds`.

## Limitations

- The LSA encoder is fitted at full rebuild and then frozen; incremental updates use the
  frozen vocabulary. `encoder_fitted_on_chunks` in health shows the drift. Re-run a full
  build after large corpus changes.
- BM25 (rank-bm25) is rebuilt in memory on every change: fine for thousands of chunks, not
  for millions. Swap `BM25Index` for a search engine behind the same interface.
- Single-process write lock; run one ingestion worker per index.

Recorded run: `artifacts/reports/lifecycle_demo.md`.
