# Technical Knowledge Retrieval & Evaluation Platform

### RAG · Hybrid Search · Reranking · FastAPI · Retrieval Evaluation · Index Operations

> **Project status: v0.1 implemented, results measured (2026-12-10).**
>
> Every component in this README exists in the repository and is covered by tests. The
> numbers in [Results](#results) come from `artifacts/evaluation/latest.json` and were produced
> by `scripts/run_evaluation.py` on the bundled corpus. Read
> [Limitations](#limitations-read-before-quoting-numbers) before quoting them: the corpus is
> small and synthetic, and the measured runs use **offline models** (LSA embeddings and a
> feature-based reranker) because pretrained model weights could not be downloaded in the
> build environment.

## 1. Project overview

A retrieval service that ingests technical documentation and returns relevant, traceable
evidence for network-troubleshooting queries:

1. Ingest approved sources (PDF, HTML, Markdown) listed in a manifest.
2. Parse and normalize without breaking technical tokens (`ALM-1007`, `%PM-4-ERR_DISABLE`).
3. Run quality checks (empty, garbled, duplicate, missing metadata).
4. Chunk (structure-aware or fixed window) with section path, page and character offsets.
5. Embed and index into Chroma (vectors) and BM25 (keywords), with SQLite as the system of record.
6. Retrieve with semantic, keyword or hybrid (RRF) search, optional query rewriting and reranking.
7. Apply metadata filters and document-level access control, then package evidence with provenance.
8. Evaluate against a labelled golden set (dev/test split) with Precision@K, Recall@K, MRR, nDCG.
9. Keep the index fresh: idempotent updates, out-of-order protection, verified deletion, crash recovery.
10. Expose everything through FastAPI with health, readiness, index stats and Prometheus metrics.

Design principles kept from the plan: evidence first, traceability, reproducibility,
measurability, operational quality, and treating document content and queries as untrusted.

## Results

All numbers: **held-out test split, 77 queries**, structure-aware chunking unless stated,
retrieval depth 20 chunks, metrics at section level (see
[docs/evaluation_methodology.md](docs/evaluation_methodology.md)). Full report:
`artifacts/reports/evaluation_report.html`.

### Headline

| | Value |
|---|---|
| nDCG@5 (default: hybrid, structure chunks) | **0.893** |
| Recall@5 / Recall@10 | 0.922 / 0.955 |
| MRR@10 | 0.913 |
| Hit@1 | 0.857 |
| Empty-result rate | 0.0 |
| Latency p50 / p95 (in-process, warm) | 3.9 ms / 5.0 ms |
| Full index build (26 docs, 112 chunks) | 1.8 s |

### Retrieval comparison (test, structure chunks)

| Configuration | P@5 | R@5 | R@10 | MRR@10 | nDCG@5 | nDCG@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|
| Semantic (LSA) | 0.270 | 0.924 | 0.948 | 0.911 | 0.893 | 0.900 | 3.85 | 4.92 |
| Keyword (BM25) | 0.262 | 0.898 | 0.948 | 0.907 | 0.889 | 0.903 | 1.00 | 1.22 |
| **Hybrid (RRF)** | 0.270 | 0.922 | 0.955 | 0.913 | 0.893 | 0.902 | 3.92 | 4.99 |
| Hybrid + rewriting | 0.270 | 0.922 | 0.955 | 0.913 | 0.895 | 0.904 | 4.09 | 9.18 |
| Hybrid + reranking | 0.268 | 0.918 | 0.950 | 0.897 | 0.884 | 0.895 | 6.11 | 7.25 |
| Hybrid + rewriting + reranking | 0.268 | 0.918 | 0.950 | 0.904 | 0.890 | 0.901 | 6.68 | 10.96 |

P@5 is capped near 0.3 because queries have 1.5 relevant sections on average.

### Chunking comparison (test, nDCG@5)

| Configuration | Structure-aware | Fixed 120 words / 30 overlap | Difference (95% CI) |
|---|---|---|---|
| Semantic | 0.893 | 0.758 | +0.134 [+0.090, +0.182] |
| Keyword | 0.889 | 0.749 | +0.141 [+0.098, +0.185] |
| Hybrid | 0.893 | 0.762 | **+0.131 [+0.091, +0.172]**, 43 wins / 4 losses |
| Hybrid + rewriting + reranking | 0.890 | 0.758 | +0.132 [+0.088, +0.183] |

### Paired differences vs plain hybrid (test, nDCG@5, 95% bootstrap CI)

| Compared with hybrid | Δ nDCG@5 | 95% CI | Wins / losses / ties |
|---|---|---|---|
| Semantic only | −0.000 | [−0.021, +0.023] | 5 / 5 / 67 |
| Keyword only | −0.004 | [−0.024, +0.015] | 6 / 8 / 63 |
| + query rewriting | +0.002 | [−0.001, +0.008] | 1 / 1 / 75 |
| + reranking | −0.009 | [−0.035, +0.017] | 2 / 8 / 67 |
| + rewriting + reranking | −0.003 | [−0.029, +0.023] | 3 / 7 / 67 |

### What the results say

1. **Chunking was the only change that made a measurable difference.** Structure-aware chunks
   beat fixed windows by about 0.13 nDCG@5 under every retrieval method, and MRR rose from
   0.76 to 0.91. Fixed windows mix the end of one section with the start of the next, so the top
   hit is often a neighbouring section. Fixed windows do reach slightly higher Recall@10 (0.957
   vs 0.948 for semantic), because one window covers up to two sections.
2. **Semantic, keyword and hybrid are statistically tied on this corpus.** All CIs include
   zero. One likely reason is that the "semantic" encoder here is LSA fitted on the corpus,
   which is still mostly lexical, so it overlaps heavily with BM25. Hybrid was kept as the
   default because it is never worse than either alone and keeps exact-identifier matching.
   This comparison needs repeating with a pretrained encoder.
3. **The tuned reranker overfitted the dev split.** Coordinate-ascent tuning raised dev nDCG@5
   from 0.895 to 0.907, but on test it scored 0.884 versus 0.893 for plain hybrid (not
   significant either way) and added about 2.5 ms p50. The feature reranker therefore stays
   **off by default** (`use_reranking=false`). Because that default was chosen after seeing test
   results, the next dataset version should confirm it.
4. **Rewriting is cheap and nearly neutral.** It changed nDCG@5 for 2 of 77 test queries and
   raised p95 latency because some queries produce three variants.
5. **Where it fails** (18 of 77 test queries not fully solved; list in
   `artifacts/reports/analysis.json`):
   - Vague symptom queries: "users complain the network is slow only in the afternoon"
     (MRR 0.2).
   - Cross-product confusion: "not enough flash space to install the new image" ranks the
     switch guide above the router's prerequisites.
   - Partial recall on multi-cause questions: intermittent packet loss lists 6 relevant sections.
   - Slices: identifier queries reach nDCG@5 0.976 (n=12) vs 0.878 for natural language
     (n=65); hard queries 0.843 vs easy 0.984.

### Index lifecycle (recorded, `artifacts/reports/lifecycle_demo.md`)

| Step | Outcome | Served value | Generation | Healthy |
|---|---|---|---|---|
| Initial ingest | added | keepalive 30 s | 1 | ✓ |
| Source edited | freshness reports `stale` | – | – | ✓ |
| Incremental ingest | updated (25 other docs unchanged) | 20 s | 2 | ✓ |
| Duplicate event | unchanged | 20 s | 2 | ✓ |
| Older event after newer | skipped_stale_event | 20 s | 2 | ✓ |
| Update with injected vector-store failure | failed, previous version still served | 20 s | 2 | ✓ |
| Retry | updated | 25 s | 3 | ✓ |
| Authorized deletion | deleted; metadata/vector/keyword remaining = 0/0/0; not retrievable | – | – | ✓ |
| Source withdrawn from manifest | freshness reports `removed_from_source` | – | – | ✓ |

### Tests

`pytest`: **86 passed** in about 40 s, covering unit, ingestion, integration (including API,
lifecycle failure injection and concurrency) and the retrieval regression gate. Bugs the
tests found during development and fixed:
- Wrapped PDF titles were truncated.
- Sections with no sentence boundaries could exceed the chunk limit.
- Keyword search briefly lost a document during an update; it is now pre-staged before the switch.

## 2. Goals and non-goals

Goals delivered in v0.1: repeatable PDF/HTML/Markdown ingestion; semantic + keyword retrieval;
documented RRF fusion; metadata filters; optional query rewriting; a reranking stage; evidence
with IDs, titles, sections, pages and source URIs; a 150-query labelled dataset; Recall@K,
Precision@K, MRR and nDCG; incremental updates and removals; FastAPI; latency, index-health and
freshness monitoring.

Non-goals (unchanged): training foundation models; a conversational assistant; claiming
retrieval metrics prove answer correctness; ingesting unapproved documents; deleting sources or
changing production stores without authorization; treating a demo as production certification.

## 3. Architecture

```text
                  Approved sources (manifest.json)
                  PDF / HTML / Markdown
                            |
              Ingestion pipeline (connector -> parse -> normalize -> quality checks)
                            |
              Chunking + provenance (section path, page, char offsets)
                            |
           +----------------+-----------------+
           v                v                 v
   LSA / ST encoder   SQLite metadata     BM25 snapshot
           |          (visibility truth)      |
           v                                  |
      Chroma vectors                          |
           +----------------+-----------------+
                            |
  query -> validation -> [rewrite] -> vector + BM25 -> RRF -> active/ACL/filter check
                            -> [rerank] -> evidence packaging -> FastAPI

  golden set -> evaluation runner -> metrics, slices, bootstrap CIs -> regression gate (CI)
  manifest changes -> incremental upsert / verified delete -> health + freshness
```

Component responsibilities, module paths and design decisions:
[docs/architecture.md](docs/architecture.md).

## 4. Technology stack (as built)

| Layer | Used | Notes |
|---|---|---|
| Language | Python 3.13 | `requirements.txt` pins exact versions |
| API | FastAPI 0.166, Uvicorn | |
| Parsing | PyMuPDF 2.2, Beautiful Soup 4.15, built-in Markdown parser | |
| Chunking | custom structure-aware + fixed-window chunkers | |
| Embeddings | **LSA** (scikit-learn TF-IDF + truncated SVD, 96 dims max) used for results; Sentence Transformers backend implemented, not run | see Limitations |
| Vector store | Chroma 1.5.9 (embedded, persistent, cosine HNSW) | |
| Keyword | rank-bm25 0.2.2 (k1 1.2, b 0.75), identifier-aware tokenizer | |
| Fusion | Reciprocal Rank Fusion, k = 60 | |
| Reranking | feature-based linear reranker (used); cross-encoder backend implemented, not run | |
| Metadata | SQLite (WAL) | documents, chunks, jobs, audit events |
| Evaluation | NumPy, custom metrics, paired bootstrap | |
| Dashboard | static HTML report (`scripts/build_report.py`) and Prometheus `/metrics` | Streamlit/Grafana not added |
| Tests / CI | pytest, GitHub Actions | |

## 5. Repository structure

```text
technical-knowledge-retrieval/
├── README.md  LICENSE  pyproject.toml  requirements.txt  .env.example  .gitignore
├── configs/        ingestion · chunking · retrieval · evaluation · observability · glossary (.yaml)
├── data/
│   ├── sample_docs/        26 docs + manifest.json (CC0, fictional products)
│   ├── golden_queries/     golden_v1.jsonl (150 labelled queries)
│   └── README.md           corpus licence, relevance policy, dataset limitations
├── docs/           architecture · data_contracts · evaluation_methodology · index_operations · api
├── src/retrieval_platform/
│   ├── api/                main.py, security.py, routes/, schemas/
│   ├── ingestion/          connectors/local.py, parsers/{pdf,html,markdown}.py, normalizer, quality, pipeline
│   ├── chunking/           chunker.py
│   ├── embeddings/         encoder.py
│   ├── indexing/           metadata_store, vector_store, keyword_index, index_manager
│   ├── retrieval/          service, semantic, lexical, fusion, query_rewriter, reranker, filters, evidence
│   ├── evaluation/         dataset, metrics, runner, regression
│   ├── observability/      logging, metrics, health
│   ├── common/             config, schemas, text
│   └── bootstrap.py
├── scripts/        build_sample_corpus · ingest_documents · build_index · inspect_index · run_evaluation
│                   tune · analyze_results · build_report · lifecycle_demo
├── tests/          unit/ ingestion/ integration/ regression/
├── artifacts/
│   ├── evaluation/         latest.json, summary.csv, per_query_*.csv, baseline.json, tuning_log.json
│   └── reports/            evaluation_report.html, analysis.json, lifecycle_demo.{md,json}
└── .github/workflows/ci.yml
```

## 6. Data contracts and provenance

Every chunk stores its document id, section path, `section_key`, page (PDF), character offsets
into the normalized text, source URI, product, version, content hash and chunker version.
`text == normalized_text[char_start:char_end]` is asserted in tests. Vector-store ids
(`<chunk_id>@g<generation>`) are never the only provenance record. Schemas:
[docs/data_contracts.md](docs/data_contracts.md).

## 7. Ingestion

- **Sources:** only files listed in `data/sample_docs/manifest.json`. Unlisted files and
  manifest paths that escape the source directory are ignored and reported.
- **Parsing:** headings become section paths: PDF from font-size ranking, HTML from h1–h4,
  Markdown from `#`. Navigation and footers are dropped, and tables are kept as `a | b` rows.
  All 26 sample documents round-trip exactly (parsed text equals the authored source).
- **Normalization:** NFKC (fixes PDF ligatures) and zero-width removal. Line wraps are joined,
  and a line ending in `-` is joined without a space so `ALM-` + `1007` stays `ALM-1007`.
- **Quality checks:** empty or near-empty text, >1% replacement characters, no sections,
  missing metadata, duplicate content, corrupt files.
- **Chunking:** structure-aware chunks hold at most 180 words and never cross a section; long
  sections split at paragraph, then sentence, then word boundaries, and tails under 25 words
  merge into the previous chunk. Fixed chunks are 120 words with 30 overlap. Configured in
  `configs/chunking.yaml`.

## 8. Retrieval

- **Semantic:** the query is embedded and Chroma returns the top 30, with metadata filters
  pushed into the `where` clause.
- **Keyword:** BM25 over `index_text` (title + heading path + text). Identifiers are indexed
  both whole and split (`alm-1007`, `alm`, `1007`).
- **Hybrid:** RRF with `k = 60`. On dev, k from 5 to 100 gave identical nDCG@5.
- **Rewriting:** rule-based, from a general networking glossary (`configs/glossary.yaml`). It
  expands acronyms, maps user vocabulary to documentation terms and normalizes identifiers. The
  original query is always kept, and rewrites get RRF weight 0.5. Rewrites never touch filters
  or access control.
- **Reranking:** a linear model over BM25, dense, coverage, heading, identifier, proximity and
  prior-rank features, with weights tuned on dev. A cross-encoder backend is available when
  weights can be downloaded.
- **Visibility and access:** candidates are joined against active SQLite rows. Documents whose
  `access_groups` do not intersect the caller's groups are dropped, and filters are re-checked.
- **Evidence:** chunk id, document id, title, section path, page, offsets, text, source URI,
  product, version, update date, index generation, score, method. A result without
  establishable provenance is dropped rather than returned.

## 9. Evaluation

- **Dataset:** 150 labelled queries (`data/golden_queries/golden_v1.jsonl`), dev 73 / test 77.
  - Categories: troubleshooting 57, concept 23, configuration 20, error message 20,
    procedure 18, alarm 12.
  - Form: 20 identifier queries, 130 natural language.
  - Difficulty: 37 easy / 74 medium / 39 hard.
- **Relevance:** section level, graded 2 (directly answers) or 1 (partially relevant). The
  policy and limitations are in [data/README.md](data/README.md).
- **Experiments:** all six required configurations × two chunkers, plus slices by category,
  query form, difficulty, acronym use and product family. Method:
  [docs/evaluation_methodology.md](docs/evaluation_methodology.md).

## 10. Incremental indexing, updates and deletions

- **Updates** are staged, then switched in one transaction, so no reader ever sees a mix of
  old and new chunks. This is tested with three concurrent reader threads during eight
  consecutive updates.
- **Change detection:** unchanged hashes are skipped, and older events never overwrite newer
  content.
- **Failures:** a failure before the switch leaves the old version serving; a crash after it is
  cleaned up by `recover()` on restart.
- **Deletion** removes metadata, vector and keyword entries and verifies all three. It keeps
  only a content-free tombstone.

Details: [docs/index_operations.md](docs/index_operations.md).

All ten operational cases from the plan are covered by tests:

| Case | Where it is tested |
|---|---|
| New document | `test_full_ingest_counts_and_health` |
| Changed document | `test_changed_document_replaces_old_chunks` |
| Unchanged reprocess | `test_reingest_is_idempotent` |
| Removal | `test_delete_removes_all_representations` |
| Parse failure | `test_quality_gates_reject_bad_sources` |
| Embedding failure (stage hooks) | `test_failures_during_update_keep_previous_version` |
| Index write failure (stage hooks) | `test_failures_during_update_keep_previous_version`, `test_vector_delete_failure_is_contained_and_repaired` |
| Retry after partial failure | `test_failures_during_update_keep_previous_version` |
| Duplicate event | `test_duplicate_event_is_noop` |
| Older version after newer | `test_older_event_after_newer_is_skipped` |

## 11. API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health`, `/ready` | liveness; dependency readiness |
| POST | `/v1/retrieve` | retrieve and package evidence |
| POST / GET | `/v1/ingest`, `/v1/ingest/{job_id}` | submit / inspect ingestion job (admin) |
| POST | `/v1/documents/{id}/reindex` | reprocess a document (admin) |
| DELETE | `/v1/documents/{id}` | verified removal (admin) |
| POST | `/v1/evaluate` | run a configuration on the golden set (admin) |
| GET | `/v1/index/stats` | index health + freshness |
| GET | `/metrics` | Prometheus text |

- **Admin endpoints** require `X-API-Key` matching `TKR_ADMIN_API_KEY`. They are disabled with
  a 503 when the key is unset, so a forgotten key never leaves them open.
- **Retrieval access groups** come from server-side key mapping (`TKR_API_KEYS`), never from
  a client header.

A request and response recorded from the running service is in [docs/api.md](docs/api.md).

## 12. Observability and index health

- **Retrieval metrics:** request and empty-result counters; histograms for end-to-end and
  per-stage latency (rewrite, embedding, vector search, keyword search, fusion, visibility
  filter, rerank); candidate counts.
- **Index metrics:** active documents and chunks, orphan and missing vectors, keyword/metadata
  drift, duplicate documents and chunks, leftover staged or retired rows, failed jobs, last
  indexed time and index age, stale/missing/withdrawn sources, chunker and encoder versions.
- **Quality:** per-run metrics, slices, dataset version and timestamp, regression vs baseline.
- **Logging:** structured JSON with a request id and a salted query fingerprint. Raw queries are
  logged only when `TKR_LOG_QUERIES=true`.

## 13. Testing

```text
tests/unit          tokenizer, normalizer, chunk boundaries, hashing, RRF, metrics (hand-computed),
                    filter consistency Python vs Chroma, rewriter, reranker features, LSA determinism
tests/ingestion     exact round-trip of every sample PDF/HTML/MD, tables, code blocks, corrupt/empty files
tests/integration   ingestion, provenance, filters, ACL, query validation, prompt-injection text as data,
                    lifecycle + failure injection + crash recovery + concurrency, full API
tests/regression    golden labels match the corpus; default config vs baseline (max drop 0.02)
```

CI (`.github/workflows/ci.yml`) runs the suite and the retrieval quality gate. It uploads JUnit
results and evaluation artifacts for review. The workflow file is included but has not yet run
on GitHub, because no remote repository was created for this deliverable.

## 14. Security and responsible data handling

- **Sources:** only approved sources are ingested, with size limits, an extension allow-list
  and a path-escape check.
- **Authorization:** document-level access control runs after retrieval, so vector filters are
  not relied on for authorization.
- **Untrusted content:** document text is treated as data. A test confirms that injected
  instructions in a document are only returned as evidence.
- **Secrets:** come from environment variables; `.env.example` holds placeholders only.
- **Deletion** covers every derived representation. Raw queries are not logged by default, and
  ingestion, update and deletion events are written to `audit_events`.

## 15. Getting started

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # pinned versions used for the published results
export PYTHONPATH=src                      # or: pip install -e .

pytest -q                                  # 86 tests, ~40 s
python scripts/build_index.py              # builds .index/ from data/sample_docs
python scripts/inspect_index.py --doc r500-alarm-reference

cp .env.example .env && set -a && . ./.env && set +a
uvicorn retrieval_platform.api.main:app --port 8000
curl -s -X POST localhost:8000/v1/retrieve -H 'content-type: application/json' \
     -d '{"query":"OSPF neighbor stuck in ExStart","top_k":3}'

python scripts/run_evaluation.py           # reproduce the results tables (~40 s)
python scripts/analyze_results.py && python scripts/build_report.py
python scripts/lifecycle_demo.py
```

To use pretrained models where downloads are allowed, run `pip install sentence-transformers`
and set `embedding.backend: sentence-transformers` and/or `reranker.backend: cross-encoder` in
`configs/retrieval.yaml`. Then re-run the evaluation and re-tune, because the published
numbers do not apply to those backends.

## 16. Roadmap status

- [x] Week 1: corpus, PDF/HTML/MD parsing, schemas, normalization, chunking, embeddings,
  Chroma, semantic retrieval
- [x] Week 2: BM25, RRF, metadata filters, query rewriting, reranker, method comparison
- [x] Week 3: versioned golden set, metrics, slices, hashing and idempotent ingestion,
  updates and deletions, regression checks
- [x] Week 4: FastAPI endpoints, job status, index stats, per-stage latency, HTML report,
  tests, CI workflow, reproducible demo

Next:
- Run the Sentence Transformers encoder and cross-encoder and repeat the comparison.
- Add a second labeller and real user queries.
- Grow the corpus by 10–100× to test BM25 rebuild cost and HNSW recall.
- Swap rank-bm25 for a search engine.
- Add a Streamlit/Grafana dashboard.

## 17. Definition of done

- [x] Documented sample corpus can be ingested (CC0, `data/README.md`)
- [x] Every indexed chunk has source provenance
- [x] Semantic and keyword retrieval both work
- [x] Hybrid fusion implemented and evaluated
- [x] Metadata filters applied consistently (vector and keyword paths tested for agreement)
- [x] Reranking compared against a baseline (it did not help; see Results)
- [x] Versioned golden query dataset (version = content hash, recorded in every run)
- [x] Retrieval metrics generated reproducibly
- [x] Updates and deletions supported and verified
- [x] FastAPI exposes retrieval and health information
- [x] Logs and metrics show latency, errors and index freshness
- [x] Tests and CI configuration produce reviewable artifacts
- [x] Documentation states limitations and measured results

## Limitations (read before quoting numbers)

- **Offline models.** The build environment could not reach the Hugging Face model hub, so:
  - "Semantic" means LSA fitted on this corpus, not a pretrained neural encoder.
  - The reranker is a hand-designed feature model, not a cross-encoder.
  - Conclusions about semantic vs keyword search and about reranking are specific to these
    backends.
- **Small, synthetic, single-author benchmark.** The corpus has 26 documents and 112 chunks.
  One author wrote both the documents and the queries, so vocabulary overlap is high and
  absolute scores are optimistic.
- **Queries were added after a first run.** Queries 91–150 and 11 documents came after the
  first run showed ceiling effects (MRR ≈ 0.99 everywhere). They were written to be harder and
  more confusable, not tuned to favour any method.
- **Tuning and the default.** Tuning used dev only. The choice of plain hybrid as the default
  was made after seeing test results.
- **Latency** is in-process on a 2-vCPU cloud container with a corpus this small; it does not
  predict latency at scale or over HTTP. The first request after start-up took 14 ms.
- **Concurrency.** Single-writer design: run one ingestion worker per index.

## 18. Demo and portfolio deliverables

| Deliverable | Where |
|---|---|
| Architecture diagram | section 3, `docs/architecture.md` |
| Ingest + traceable query demo | `scripts/build_index.py`, `docs/api.md` (recorded response) |
| Retrieval comparison | Results; `artifacts/evaluation/summary.csv` |
| Golden dataset | `data/golden_queries/golden_v1.jsonl`, `data/README.md` |
| Evaluation report | `artifacts/reports/evaluation_report.html` |
| Index lifecycle demo | `artifacts/reports/lifecycle_demo.md` |
| API documentation | `docs/api.md`, `/docs` (OpenAPI) |
| CI report | `.github/workflows/ci.yml` (JUnit + evaluation artifacts on each run) |

### Resume bullet (true for this implementation)

> Built a technical-documentation retrieval service in Python/FastAPI with PDF/HTML/Markdown
> ingestion, structure-aware chunking, Chroma + BM25 hybrid search (RRF), and an idempotent
> index lifecycle with staged updates, verified deletion and crash recovery (86 tests). Created
> a 150-query graded golden set with a held-out split and bootstrap significance testing.
> Structure-aware chunking raised nDCG@5 from 0.76 to 0.89 (+0.13, 95% CI +0.09 to +0.17),
> while a dev-tuned reranker was shown to overfit and was left disabled.

## 19. References

- FastAPI: https://fastapi.tiangolo.com/
- Sentence Transformers: https://www.sbert.net/
- Chroma: https://docs.trychroma.com/
- PyMuPDF: https://pymupdf.readthedocs.io/
- Beautiful Soup: https://www.crummy.com/software/BeautifulSoup/bs4/doc/
- rank-bm25: https://github.com/dorianbrown/rank_bm25
- Pytest: https://docs.pytest.org/
- Cormack, Clarke & Buettcher (2009), Reciprocal Rank Fusion: https://dl.acm.org/doi/10.1145/1571941.1572114

---

**Maintainer note:** for every published benchmark, record:
- corpus source and licence
- model versions (`encoder_version` is written into every run)
- chunking configuration
- index version
- dataset version (content hash)
- measured results, by re-running `scripts/run_evaluation.py`
