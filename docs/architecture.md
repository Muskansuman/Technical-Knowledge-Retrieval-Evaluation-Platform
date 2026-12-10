# Architecture

```text
 data/sample_docs/manifest.json  (approved sources only)
            |
   LocalManifestConnector ── discover / read (size limit, path-escape check)
            |
   parsers (PyMuPDF · BeautifulSoup · Markdown) ──> normalizer (NFKC, hyphen-safe line joins)
            |
   quality checks (empty, garbled, duplicate content, required metadata)
            |
   chunker (structure-aware | fixed window) ── provenance: section path, page, char offsets
            |
   IndexManager ──┬── SQLite metadata store  (source of truth for visibility: status='active')
                  ├── Chroma vector store     (embeddings + filter metadata, no text)
                  └── BM25 snapshot           (rebuilt atomically from active chunks)

 query ─> validate ─> [rewrite] ─> vector search ┐
                                   BM25 search   ┴─> RRF ─> active/ACL/filter check ─> [rerank] ─> evidence
```

| Module | Path |
|---|---|
| Connector, parsers, normalizer, quality, pipeline | `src/retrieval_platform/ingestion/` |
| Chunkers | `src/retrieval_platform/chunking/chunker.py` |
| Encoders (LSA offline; Sentence Transformers optional) | `src/retrieval_platform/embeddings/encoder.py` |
| Metadata store, vector store, BM25, index lifecycle | `src/retrieval_platform/indexing/` |
| Retrieval service, fusion, rewriter, reranker, evidence | `src/retrieval_platform/retrieval/` |
| Metrics, runner, regression | `src/retrieval_platform/evaluation/` |
| Logging, metrics registry, freshness/readiness | `src/retrieval_platform/observability/` |
| FastAPI app | `src/retrieval_platform/api/` |

Design decisions:

- **SQLite decides visibility.** Vectors and BM25 entries are looked up by id and then
  joined against `chunks.status='active'`. Partial writes, crashes and orphan vectors can
  therefore never surface stale or half-updated content (tested in
  `tests/integration/test_index_lifecycle.py`).
- **One vector database.** Chroma (embedded, persistent). No text is stored in Chroma, so a
  deletion has fewer copies to clean.
- **Offline-first models.** The build environment could not download model weights, so the
  measured results use an LSA encoder and a feature-based reranker. The Sentence Transformers
  encoder and cross-encoder are implemented behind the same interfaces
  (`embedding.backend` / `reranker.backend` in `configs/retrieval.yaml`) but were not run.
