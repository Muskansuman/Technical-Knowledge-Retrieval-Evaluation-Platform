# Data

## sample_docs/ — sample corpus (CC0-1.0)

26 documents (8 PDF, 7 HTML, 11 Markdown; 112 sections, ~5,500 words of body text) about network
troubleshooting for three **fictional** products: the NetEdge R500 router, SwitchCore S300
switch and AirLink W20 access point, plus vendor-neutral guides (DNS/DHCP, latency, SNMP,
NTP, TCP). All text was written for this project; alarm codes, commands and error strings
are invented and do not document real equipment. Released under CC0-1.0.

- Source text: `scripts/corpus_content.py`; rendered with `python scripts/build_sample_corpus.py`.
- `manifest.json` is the list of **approved sources** and their metadata (product, version,
  document type, dates, access groups). Files not listed there are ignored by ingestion.
- Two firmware guides for the same product at different versions (R500 1.2 and 2.0) and
  overlapping topics across products (three firmware guides, two alarm references) are
  deliberate, to exercise version filters and confusable retrieval.

## golden_queries/golden_v1.jsonl — labelled evaluation set

150 queries, one JSON object per line:

| field | meaning |
|---|---|
| `query_id` | stable id `q-NNN` |
| `query` | user query text |
| `category` | troubleshooting, concept, configuration, error_message, procedure, alarm |
| `query_form` | `identifier` (alarm codes, error strings, config keys) or `natural_language` |
| `has_acronym` | query contains a networking acronym |
| `difficulty` | easy / medium / hard (hard = symptom phrasing with little word overlap) |
| `split` | `dev` (73, used for tuning) or `test` (77, held out); assigned by hash of query_id |
| `relevant` | `{"<document_id>#<section-slug>": grade}` — 2 = directly answers, 1 = partially relevant |
| `filters` | optional metadata filters applied to the query (6 queries) |

**Relevance policy.** The unit is a document section (leaf heading). Grade 2: the section
answers the question on its own. Grade 1: the section is useful supporting evidence (a
related cause, a cross-reference, the same fact for another version). Every query has at
least one grade-2 section; sections not listed are treated as not relevant.

**Known limitations.** One author wrote both the corpus and the queries, without a second
reviewer, so vocabulary overlap is higher than with real user queries and absolute scores
are optimistic. Queries 91–150 were added after a first run showed ceiling effects; they
target confusable documents and symptom-style phrasing. Treat the set as a regression and
comparison tool, not as an estimate of production quality.
