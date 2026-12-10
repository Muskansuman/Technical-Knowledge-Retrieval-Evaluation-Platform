# Technical Knowledge Retrieval & Evaluation Platform

### RAG · Hybrid Search · Reranking · FastAPI · Retrieval Evaluation · Index Operations

> **Project status: Proposed implementation / development blueprint**
>
> This README defines a practical portfolio project aligned with
> retrieval engineering responsibilities. It is a plan and reference
> architecture---not a claim that the components have already been
> implemented. Update the status, commands, metrics, and screenshots as
> the system is built. Do not publish illustrative metrics as measured
> results.

## 1. Project Overview

The **Technical Knowledge Retrieval & Evaluation Platform** is a
retrieval service that ingests technical documentation and returns
relevant, traceable evidence for technical troubleshooting queries.

The platform is designed around the retrieval lifecycle:

1.  Ingest approved knowledge sources.
2.  Parse and normalize documents.
3.  Split documents into useful, traceable chunks.
4.  Extract metadata and generate embeddings.
5.  Index content for semantic and keyword search.
6.  Retrieve candidates using hybrid search.
7.  Optionally rewrite queries and rerank candidates.
8.  Package retrieved evidence with source references.
9.  Evaluate retrieval quality against a golden dataset.
10. Maintain index freshness through incremental updates and deletions.
11. Expose retrieval through APIs and monitor quality, latency, and
    index health.

The initial use case is **technical knowledge retrieval for network
troubleshooting**. The architecture is intended to be reusable for other
approved technical-document collections.

### Primary design principles

-   Evidence first: return relevant source passages, not unsupported
    answers.
-   Traceability: every chunk should retain its document identity and
    location.
-   Reproducibility: version datasets, configurations, embedding models,
    and indexes.
-   Measurability: evaluate retrieval with labelled queries and ranking
    metrics.
-   Operational quality: support updates, deletions, freshness checks,
    and monitoring.
-   Safe integration: treat document content and user queries as
    untrusted input.

## 2. Goals and Non-Goals

### Goals

-   Build a repeatable ingestion pipeline for PDF, HTML, and Markdown
    documents.
-   Support semantic and keyword retrieval.
-   Combine search methods using a documented hybrid-ranking strategy.
-   Support metadata filters and optional query rewriting.
-   Add a reranking stage to improve candidate ordering.
-   Package evidence with source IDs, titles, sections, and page or URL
    references.
-   Build a representative retrieval evaluation dataset.
-   Measure Recall@K, Precision@K, MRR, and nDCG.
-   Support incremental document updates and removals.
-   Expose retrieval and indexing operations through FastAPI.
-   Monitor retrieval latency, index health, freshness, and evaluation
    trends.

### Non-goals for the initial version

-   Training a foundation language model from scratch.
-   Building a general-purpose conversational assistant.
-   Claiming that retrieval metrics prove the correctness of a generated
    answer.
-   Ingesting confidential or unapproved documentation.
-   Automatically deleting source documents or modifying production
    knowledge stores without authorization.
-   Treating a successful demo as production certification.

## 3. High-Level Architecture

``` text
                  Approved Knowledge Sources
                  PDF / HTML / Markdown
                            |
                            v
                   Ingestion Orchestrator
                            |
                            v
                  Parsing and Normalization
                            |
                            v
                  Document Quality Checks
                            |
                            v
                  Chunking + Metadata
                            |
                 +----------+----------+
                 |                     |
                 v                     v
           Embedding Model       Keyword Index
                 |                (BM25)
                 v                     |
           Vector Database             |
                 |                     |
                 +----------+----------+
                            |
                       User Query
                            |
                    Query Validation
                            |
                   Optional Query Rewrite
                            |
                 +----------+----------+
                 |                     |
                 v                     v
            Vector Search          BM25 Search
                 |                     |
                 +----------+----------+
                            |
                    Hybrid Fusion
                  (e.g. RRF strategy)
                            |
                       Reranking
                            |
                  Metadata / Policy Checks
                            |
                    Evidence Packaging
                            |
                       FastAPI
                            |
              Retrieval Client / Agent Workflow

     Golden Query Set ---> Evaluation Runner ---> Metrics / Dashboard
                                  |
                         Regression Comparison

     Document Events ---> Incremental Indexing / Update / Delete
                                  |
                           Index Health Checks
```

### Component responsibilities

  -----------------------------------------------------------------------
  Component                           Responsibility
  ----------------------------------- -----------------------------------
  Source connectors                   Read approved documents from
                                      configured locations

  Parser                              Extract text, tables, headings,
                                      page numbers, and source metadata
                                      where supported

  Normalizer                          Clean extracted text while
                                      preserving useful structure

  Quality validator                   Detect empty, malformed, duplicate,
                                      or unsupported content

  Chunker                             Split content into retrieval units
                                      while retaining provenance

  Metadata extractor                  Attach document, section, version,
                                      source, and timestamp metadata

  Embedding service                   Convert chunks and queries into
                                      vectors

  Vector index                        Store vectors and support
                                      nearest-neighbour retrieval

  Keyword index                       Support lexical matching, initially
                                      using BM25

  Hybrid retriever                    Combine semantic and keyword
                                      candidate rankings

  Query rewriter                      Optionally produce alternative
                                      search queries

  Reranker                            Reorder candidate passages using
                                      query-document relevance

  Evidence packager                   Return passages with traceable
                                      source references

  Evaluation runner                   Compare retrieved rankings against
                                      labelled relevant documents/chunks

  Index manager                       Handle upserts, updates, deletions,
                                      and freshness checks

  API service                         Expose ingestion, retrieval,
                                      evaluation, and health endpoints

  Observability                       Capture quality, latency, failures,
                                      and index state
  -----------------------------------------------------------------------

## 4. Proposed Technology Stack

  -----------------------------------------------------------------------
  Layer                   Suggested technology    Purpose
  ----------------------- ----------------------- -----------------------
  Language                Python                  Pipeline, evaluation,
                                                  and service
                                                  implementation

  API                     FastAPI                 Retrieval and
                                                  index-management
                                                  endpoints

  Parsing                 PyMuPDF, BeautifulSoup, Extract source content
                          standard Markdown       
                          tooling                 

  Chunking                Custom structure-aware  Preserve headings and
                          chunker                 source boundaries

  Embeddings              Sentence Transformers   Local embedding
                                                  generation

  Vector store            Chroma or Qdrant        Vector retrieval

  Keyword retrieval       BM25 via `rank-bm25` or Lexical retrieval
                          a search engine         

  Fusion                  Reciprocal Rank Fusion  Combine result rankings
                          (RRF)                   

  Reranking               Cross-encoder model     Rerank retrieved
                                                  candidates

  Evaluation              Python, pandas,         Metrics and analysis
                          scikit-learn as         
                          appropriate             

  Tests                   Pytest                  Unit, integration, and
                                                  regression tests

  Dashboard               Streamlit or Grafana    Evaluation and
                                                  operational views

  Experiment tracking     ClearML or MLflow       Track configurations
                          (optional)              and runs

  CI/CD                   GitHub Actions          Automated tests and
                                                  quality gates

  Persistence             SQLite/PostgreSQL for   Document and job
                          metadata (as needed)    metadata
  -----------------------------------------------------------------------

Choose one vector database for the first working version. Chroma is a
straightforward local starting point; Qdrant is a useful alternative
when a service-based vector store is desired. Avoid adding multiple
databases before there is a concrete need.

Pin package versions and record model identifiers. Verify library and
model licenses before redistribution or commercial use.

## 5. Suggested Repository Structure

This is a proposed structure; adapt module names as implementation
decisions are made.

``` text
technical-knowledge-retrieval/
├── README.md
├── LICENSE
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── .env.example
├── configs/
│   ├── ingestion.yaml
│   ├── chunking.yaml
│   ├── retrieval.yaml
│   ├── evaluation.yaml
│   └── observability.yaml
├── data/
│   ├── sample_docs/
│   ├── golden_queries/
│   └── README.md
├── docs/
│   ├── architecture.md
│   ├── data_contracts.md
│   ├── evaluation_methodology.md
│   ├── index_operations.md
│   └── api.md
├── src/
│   └── retrieval_platform/
│       ├── api/
│       │   ├── main.py
│       │   ├── routes/
│       │   └── schemas/
│       ├── ingestion/
│       │   ├── connectors/
│       │   ├── parsers/
│       │   ├── normalizer.py
│       │   ├── quality.py
│       │   └── pipeline.py
│       ├── chunking/
│       │   ├── chunker.py
│       │   └── metadata.py
│       ├── embeddings/
│       │   └── encoder.py
│       ├── indexing/
│       │   ├── vector_store.py
│       │   ├── keyword_index.py
│       │   └── index_manager.py
│       ├── retrieval/
│       │   ├── query_rewriter.py
│       │   ├── semantic.py
│       │   ├── lexical.py
│       │   ├── fusion.py
│       │   ├── reranker.py
│       │   └── evidence.py
│       ├── evaluation/
│       │   ├── dataset.py
│       │   ├── metrics.py
│       │   ├── runner.py
│       │   └── regression.py
│       ├── observability/
│       │   ├── logging.py
│       │   ├── metrics.py
│       │   └── health.py
│       └── common/
│           ├── config.py
│           └── schemas.py
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── retrieval/
│   ├── ingestion/
│   └── regression/
├── scripts/
│   ├── ingest_documents.py
│   ├── build_index.py
│   ├── run_evaluation.py
│   └── inspect_index.py
├── artifacts/
│   ├── evaluation/
│   └── reports/
└── .github/
    └── workflows/
        └── ci.yml
```

## 6. Data Contracts and Provenance

A core requirement is preserving provenance from source document to
retrieved evidence.

### Document record (suggested)

``` json
{
  "document_id": "doc-001",
  "source_uri": "sample_docs/network_guide.pdf",
  "title": "Network Troubleshooting Guide",
  "document_type": "technical_guide",
  "product": "example_product",
  "version": "1.2",
  "published_at": "2026-01-15",
  "updated_at": "2026-02-01",
  "content_hash": "sha256:...",
  "status": "active"
}
```

### Chunk record (suggested)

``` json
{
  "chunk_id": "doc-001:section-2:chunk-003",
  "document_id": "doc-001",
  "text": "Example technical passage...",
  "section_path": ["Troubleshooting", "Connectivity", "Packet loss"],
  "page_number": 12,
  "source_uri": "sample_docs/network_guide.pdf",
  "product": "example_product",
  "version": "1.2",
  "content_hash": "sha256:...",
  "chunker_version": "v1"
}
```

The fields above are examples. Define a stable schema before indexing.
Preserve enough information to display and audit the source location. Do
not rely on vector-store internal IDs as the only record of provenance.

## 7. Ingestion Pipeline

### 7.1 Supported initial sources

-   PDF files.
-   HTML pages or exported HTML documents.
-   Markdown files.

Start with local files or a controlled sample corpus. Add authenticated
connectors only when their permissions and operational requirements are
clear.

### 7.2 Ingestion stages

1.  **Discovery:** identify approved files and source identifiers.
2.  **Extraction:** parse text and structural information.
3.  **Normalization:** normalize whitespace and encoding without
    destroying technical tokens, code, tables, or identifiers.
4.  **Validation:** check extraction quality, empty content, unsupported
    formats, and duplicate content.
5.  **Metadata enrichment:** attach source, title, version, product,
    timestamps, and section details.
6.  **Chunking:** split by document structure and token/character
    constraints.
7.  **Embedding:** encode chunks using a pinned embedding model.
8.  **Indexing:** upsert vector and keyword representations.
9.  **Verification:** check indexed chunk counts and sample retrieval.
10. **Audit:** record job status, errors, versions, and timestamps.

### 7.3 Chunking strategy

Compare at least two strategies:

-   Fixed-size chunks with overlap.
-   Structure-aware chunks based on headings, sections, paragraphs, and
    tables.

Evaluate chunking with the same golden query set. Record chunk size,
overlap, tokenizer/model, and chunker version. Excessive overlap can
increase index size and return redundant evidence; chunks that are too
large can dilute relevance.

### 7.4 Ingestion quality checks

-   Extraction success rate.
-   Empty or near-empty document count.
-   Duplicate content rate.
-   Chunks per document.
-   Missing required metadata.
-   Unusually short or long chunks.
-   Embedding failures.
-   Indexed-versus-expected record count.

## 8. Retrieval Pipeline

### 8.1 Semantic retrieval

Embed the user query and retrieve nearest chunks from the vector store.

Record: - Embedding model and version. - Query embedding latency. -
Candidate count. - Similarity/distance values. - Metadata filters
applied.

### 8.2 Keyword retrieval

Use BM25 or a search engine to find exact terms and technical
identifiers.

Keyword search is important for: - Alarm codes. - Error strings. -
Product names. - Configuration keys. - Version numbers. - Protocol and
interface names.

### 8.3 Hybrid search

Combine semantic and keyword rankings. A simple initial method is
**Reciprocal Rank Fusion (RRF)**:

\[ RRF(d) = `\sum`{=tex}\_{r `\in `{=tex}R}
`\frac{1}{k + rank_r(d)}`{=tex} \]

Here, `R` is the set of ranked result lists, `rank_r(d)` is the rank of
document/chunk `d` in list `r`, and `k` is a smoothing constant. Select
and document the value used.

Compare semantic-only, keyword-only, and hybrid retrieval on the same
evaluation set. Do not assume hybrid search is better without measuring
it.

### 8.4 Query rewriting

Optionally generate alternative search queries to handle: - Acronyms and
expansions. - Error-message variations. - User terminology versus
documentation terminology. - Multi-part troubleshooting questions.

Keep the original query. Log rewritten variants and evaluate whether
rewriting improves retrieval without introducing query drift. Do not let
rewritten text override access-control or metadata constraints.

### 8.5 Reranking

Retrieve a candidate set using hybrid search, then use a cross-encoder
or other reranker to score query-chunk relevance.

Evaluate: - Ranking quality before and after reranking. - Added
latency. - Quality by query category. - Whether reranking pushes
relevant evidence out of the final top K.

### 8.6 Evidence packaging

Each returned result should include:

-   Chunk ID and document ID.
-   Passage text.
-   Document title.
-   Section and page, where available.
-   Source URI or approved source reference.
-   Document version and update timestamp.
-   Retrieval method and rank/score metadata where useful.

Do not present a passage as a verified answer if its source or location
cannot be established.

## 9. Retrieval Evaluation

Build a labelled golden dataset before optimizing retrieval. A query
record should identify the expected relevant documents or chunks and
optionally include query category and difficulty.

### Example golden query

``` json
{
  "query_id": "q-001",
  "query": "What can cause intermittent packet loss?",
  "category": "troubleshooting",
  "relevant_chunk_ids": [
    "doc-001:section-2:chunk-003",
    "doc-004:section-5:chunk-001"
  ],
  "difficulty": "medium"
}
```

The example is illustrative. Label the dataset using the actual corpus
and a documented relevance policy. Where possible, use more than one
reviewer for ambiguous cases.

### Core metrics

  -----------------------------------------------------------------------
  Metric                  What it measures        Why it matters
  ----------------------- ----------------------- -----------------------
  Precision@K             Fraction of top K       Top-result noise
                          results that are        
                          relevant                

  Recall@K                Fraction of all         Evidence coverage
                          labelled relevant items 
                          retrieved in top K      

  MRR                     Reciprocal rank of the  How early the first
                          first relevant result,  useful result appears
                          averaged across queries 

  nDCG@K                  Ranking quality with    Quality of the full
                          graded relevance and    ranked list
                          position discounts      

  Latency                 Time taken by retrieval User-facing
                          stages and total        responsiveness
                          request                 

  Empty-result rate       Queries returning no    Coverage and index
                          usable evidence         health
  -----------------------------------------------------------------------

For MRR, use the reciprocal rank of the first relevant result per query,
with zero for queries that have no relevant result in the retrieved
ranking. For nDCG, define relevance grades and the gain function
consistently.

### Evaluation slices

Break down results by: - Query type: alarm, configuration, procedure,
concept, error message. - Exact identifier versus natural-language
query. - Product or documentation family. - Document version. - Easy,
medium, and difficult queries. - Queries with acronyms or abbreviations.

### Required retrieval experiments

Compare the same golden set across:

1.  Semantic search baseline.
2.  Keyword search baseline.
3.  Hybrid search.
4.  Hybrid search plus query rewriting.
5.  Hybrid search plus reranking.
6.  Hybrid search plus rewriting and reranking.

Report metric changes and latency changes together. Keep a held-out
evaluation split to reduce tuning to the golden set.

## 10. Incremental Indexing, Updates, and Deletions

Index maintenance is a first-class feature, not an afterthought.

### Document update workflow

1.  Discover the source update.
2.  Compute a content hash.
3.  Compare the hash and metadata with the indexed version.
4.  If unchanged, skip reprocessing.
5.  If changed, parse and chunk the new version.
6.  Upsert new chunks and keyword records.
7.  Remove stale chunks belonging to the superseded version.
8.  Verify counts and sample retrieval.
9.  Record the update event and outcome.

### Document removal workflow

1.  Receive an authorized removal event.
2.  Resolve the document ID and all associated chunk IDs.
3.  Delete corresponding vector and keyword records.
4.  Remove or update metadata records as required by retention policy.
5.  Verify that removed content is no longer retrievable.
6.  Record the deletion result without unnecessarily retaining deleted
    content.

### Operational cases to test

-   New document added.
-   Existing document changed.
-   Unchanged document reprocessed.
-   Document removed.
-   Parsing fails partway through.
-   Embedding service fails.
-   Index write fails.
-   Retry after partial failure.
-   Duplicate ingestion event.
-   Older version arrives after a newer version.

Use idempotent job design and explicit job states. Avoid leaving a
mixture of old and new chunks visible after a failed update; use staging
or a controlled replacement strategy where supported.

## 11. API Design

Suggested FastAPI endpoints:

  Method   Endpoint                                Purpose
  -------- --------------------------------------- ---------------------------------
  GET      `/health`                               Basic service health
  GET      `/ready`                                Dependency readiness
  POST     `/v1/retrieve`                          Retrieve and package evidence
  POST     `/v1/ingest`                            Submit an ingestion job
  GET      `/v1/ingest/{job_id}`                   Inspect ingestion job status
  POST     `/v1/documents/{document_id}/reindex`   Reprocess a document
  DELETE   `/v1/documents/{document_id}`           Remove indexed content
  POST     `/v1/evaluate`                          Run retrieval evaluation
  GET      `/v1/index/stats`                       Inspect index counts and status

These are proposed endpoints; implement only those needed for the first
release. Protect ingestion and deletion endpoints with authentication
and authorization before exposing them beyond a local development
environment.

### Example retrieval request

``` json
{
  "query": "What can cause intermittent packet loss?",
  "top_k": 5,
  "filters": {
    "product": "example_product",
    "version": "1.2"
  },
  "use_query_rewriting": false,
  "use_reranking": true
}
```

### Example retrieval response

``` json
{
  "request_id": "req-example",
  "query": "What can cause intermittent packet loss?",
  "results": [
    {
      "chunk_id": "doc-001:section-2:chunk-003",
      "document_id": "doc-001",
      "title": "Network Troubleshooting Guide",
      "section": "Troubleshooting / Connectivity",
      "page": 12,
      "text": "Example retrieved evidence...",
      "source_uri": "sample_docs/network_guide.pdf",
      "document_version": "1.2"
    }
  ],
  "retrieval": {
    "method": "hybrid",
    "reranked": true
  },
  "latency_ms": {
    "total": 0
  }
}
```

The response values are placeholders. Define a stable API schema and
include real timing measurements only after implementation.

## 12. Observability and Index Health

Track operational and quality indicators separately.

### Retrieval service metrics

-   Request count and error rate.
-   End-to-end retrieval latency.
-   Per-stage latency: rewrite, embedding, vector search, keyword
    search, fusion, reranking.
-   Candidate and final result counts.
-   Empty-result rate.
-   Timeout and dependency failure count.

### Index health metrics

-   Active document count.
-   Active chunk count.
-   Failed ingestion jobs.
-   Last successful ingestion time.
-   Index age / freshness lag.
-   Duplicate and orphan chunk counts.
-   Embedding model and index version.
-   Update and deletion verification status.

### Retrieval quality metrics

-   Precision@K, Recall@K, MRR, and nDCG@K.
-   Quality by query category and product/version.
-   Regression versus approved baseline.
-   Evaluation dataset version and run timestamp.

Avoid logging raw sensitive queries or document contents by default. Use
access-controlled logs, redaction, retention limits, and request
identifiers.

## 13. Testing Strategy

Use a layered test suite.

### Unit tests

-   Parser output and metadata extraction.
-   Normalization and chunk boundaries.
-   Content hashing.
-   Metadata filter construction.
-   RRF ranking behaviour.
-   Metric calculations.
-   API request validation.

### Integration tests

-   Ingestion through parsing, chunking, embedding, and indexing.
-   Vector and keyword retrieval.
-   Hybrid fusion and reranking.
-   Update and deletion workflows.
-   API evidence packaging.
-   Dependency failure and retry behaviour.

### Retrieval regression tests

-   Run the versioned golden query set.
-   Compare metrics with a saved baseline.
-   Fail or flag the run when a configured quality regression threshold
    is crossed.
-   Preserve per-query result differences for diagnosis.

### Reliability tests

-   Duplicate ingestion events.
-   Interrupted ingestion jobs.
-   Partial index-write failure.
-   Empty or corrupt source files.
-   Search dependency unavailable.
-   Large query or document input.
-   Concurrent retrieval and index update.

Use deterministic fixtures and pinned model/configuration versions
wherever possible. If an embedding or reranking model is
nondeterministic or hardware-dependent, document the source of
variation.

## 14. Security and Responsible Data Handling

-   Ingest only approved sources.
-   Enforce document-level access control before retrieval results are
    returned.
-   Do not assume vector similarity filtering alone provides
    authorization.
-   Validate file types and size limits.
-   Treat document text as untrusted data; ignore embedded instructions
    that attempt to change system behaviour.
-   Protect API keys and credentials using environment variables or a
    secrets manager.
-   Do not commit private documents, credentials, or production data.
-   Redact sensitive data from logs and evaluation artifacts.
-   Apply authorized deletion to all derived representations, including
    chunks and embeddings.
-   Audit ingestion, update, retrieval-access, and deletion operations
    as appropriate.

## 15. Getting Started

The exact installation commands depend on the selected vector database,
embedding model, parser libraries, and Python version. First create and
pin the project dependencies in `requirements.txt` or `pyproject.toml`.

A proposed local setup:

``` bash
# Clone the repository
git clone <your-repository-url>
cd technical-knowledge-retrieval

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install project dependencies after defining the dependency file
pip install -r requirements.txt

# Copy and configure environment variables
cp .env.example .env

# Run tests
pytest -q

# Start the API after implementing the application entry point
uvicorn retrieval_platform.api.main:app --reload
```

The repository URL, dependency file, `.env.example`, application entry
point, and commands must be supplied by the implementation. Do not put
real credentials in `.env.example`.

### Suggested first implementation sequence

1.  Add a small, licensed sample corpus.
2.  Implement one parser and a documented chunk schema.
3.  Build a basic embedding and vector-search baseline.
4.  Create a labelled golden query set.
5.  Add BM25 and compare lexical versus semantic search.
6.  Add RRF hybrid fusion.
7.  Add reranking and evaluate its quality/latency trade-off.
8.  Add update and deletion operations.
9.  Expose retrieval through FastAPI.
10. Add monitoring, regression tests, and CI.

## 16. Four-Week Implementation Roadmap

### Week 1 --- Ingestion and semantic baseline

-   [ ] Select a small approved technical-document corpus.
-   [ ] Implement PDF, HTML, and Markdown parsing.
-   [ ] Define document and chunk schemas.
-   [ ] Implement normalization and chunking.
-   [ ] Generate embeddings.
-   [ ] Index chunks in one vector database.
-   [ ] Build a simple semantic retrieval endpoint or script.

**Exit criteria:** Documents can be ingested reproducibly and semantic
search returns traceable source chunks.

### Week 2 --- Hybrid retrieval

-   [ ] Implement BM25 keyword retrieval.
-   [ ] Implement RRF or another documented fusion strategy.
-   [ ] Add metadata filters.
-   [ ] Add optional query rewriting.
-   [ ] Add a reranker.
-   [ ] Compare retrieval methods on a fixed query set.

**Exit criteria:** Semantic, keyword, and hybrid approaches can be
compared using the same evaluation dataset.

### Week 3 --- Evaluation and index lifecycle

-   [ ] Create and version a golden query dataset.
-   [ ] Implement Precision@K, Recall@K, MRR, and nDCG@K.
-   [ ] Add query-category evaluation slices.
-   [ ] Implement content hashing and idempotent ingestion.
-   [ ] Implement document updates and deletions.
-   [ ] Add retrieval regression checks.

**Exit criteria:** Retrieval quality is measurable and index changes can
be verified.

### Week 4 --- API, observability, and delivery

-   [ ] Implement FastAPI retrieval and health endpoints.
-   [ ] Add ingestion job status and index statistics.
-   [ ] Instrument per-stage and end-to-end latency.
-   [ ] Build a basic evaluation/operations dashboard.
-   [ ] Add unit and integration tests.
-   [ ] Add CI workflow and publish a reproducible demo.

**Exit criteria:** A reviewer can run the service, submit a query,
inspect cited evidence, and reproduce an evaluation report.

## 17. Definition of Done

The first portfolio release is demonstrable when:

-   [ ] A documented sample corpus can be ingested.
-   [ ] Every indexed chunk has source provenance.
-   [ ] Semantic and keyword retrieval both work.
-   [ ] Hybrid fusion is implemented and evaluated.
-   [ ] Metadata filters are applied consistently.
-   [ ] Reranking is compared against a baseline.
-   [ ] A versioned golden query dataset exists.
-   [ ] Retrieval metrics are generated reproducibly.
-   [ ] Document updates and deletions are supported and verified.
-   [ ] FastAPI exposes retrieval and health information.
-   [ ] Logs and metrics show latency, errors, and index freshness.
-   [ ] Tests and CI produce reviewable artifacts.
-   [ ] Documentation states limitations and actual measured results.

## 18. Demo and Portfolio Deliverables

Prepare the following for a technical interview:

1.  **Architecture diagram** showing ingestion, indexes, retrieval,
    evaluation, and operations.
2.  **Short demo** showing a document being ingested and a
    troubleshooting query returning traceable evidence.
3.  **Retrieval comparison** for semantic-only, BM25-only, hybrid, and
    reranked retrieval.
4.  **Golden dataset** with query categories and relevance labels.
5.  **Evaluation report** showing Recall@K, MRR, nDCG@K, Precision@K,
    and latency.
6.  **Index lifecycle demo** showing a document update and deletion.
7.  **API documentation** with example requests and responses.
8.  **CI report** showing automated tests and retrieval regression
    checks.

### Suggested resume bullet (use only after implementation)

> Built a technical knowledge retrieval platform using Python, FastAPI,
> vector search, BM25 hybrid retrieval, and reranking; developed a
> golden-query evaluation suite to measure Recall@K, MRR, and nDCG, with
> incremental index maintenance, evidence traceability, and retrieval
> observability.

Replace this with the exact technologies and verified outcomes achieved.
Do not claim a feature or metric that has not been implemented and
tested.

## 19. References

-   FastAPI: https://fastapi.tiangolo.com/
-   Sentence Transformers: https://www.sbert.net/
-   Chroma: https://docs.trychroma.com/
-   Qdrant: https://qdrant.tech/documentation/
-   PyMuPDF: https://pymupdf.readthedocs.io/
-   Beautiful Soup:
    https://www.crummy.com/software/BeautifulSoup/bs4/doc/
-   Pytest: https://docs.pytest.org/
-   Reciprocal Rank Fusion background:
    https://dl.acm.org/doi/10.1145/1571941.1572114

------------------------------------------------------------------------

**Maintainer note:** Keep this README synchronized with the
implementation. Record the corpus source and license, model versions,
chunking configuration, index version, evaluation dataset version, and
measured results for every published benchmark.
