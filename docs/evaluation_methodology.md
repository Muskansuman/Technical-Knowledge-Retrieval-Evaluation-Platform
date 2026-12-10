# Evaluation methodology

- **Unit of relevance: section.** Each retrieved chunk is expanded to the sections it covers
  (`section_keys`), de-duplicated in rank order, then scored. This lets chunkers with
  different granularity be compared on the same labels.
- **Depth:** 20 chunks per query are retrieved; metrics use the first K sections.
- **Metrics:** Precision@K (divides by K), Recall@K (divides by labelled relevant count),
  MRR@10 (0 if no relevant section in the top 10), nDCG@K with gain `2^grade − 1` and
  `1/log2(rank+1)` discount, Hit@K, empty-result rate. Precision@5 is bounded by the number of
  relevant sections per query (1.5 on average), so its maximum here is about 0.3.
- **Splits:** `dev` (73) for tuning, `test` (77) held out. Split is a hash of `query_id`.
- **Tuning** (`scripts/tune.py`, dev only): RRF k, rewrite weight, and the reranker's
  feature weights by coordinate ascent on dev nDCG@5. Log: `artifacts/evaluation/tuning_log.json`.
- **Significance** (`scripts/analyze_results.py`): paired per-query differences on the test
  split with a 95% percentile bootstrap CI (10,000 resamples, seed 7) and win/loss/tie counts.
  A difference is called significant only if the CI excludes zero.
- **Latency:** in-process wall time per stage, best of 3 repetitions per query after one
  warm-up query; p50/p95 over queries. No HTTP or network time is included.
- **Regression gate:** `configs/evaluation.yaml → regression` compares the default
  configuration on the test split with `artifacts/evaluation/baseline.json`; a drop larger than
  0.02 in nDCG@5, Recall@5 or MRR@10 fails CI. A changed golden file (hash mismatch) also fails
  until the baseline is reviewed and refreshed with `--update-baseline`.

Reproduce:

```bash
python scripts/tune.py                 # optional: dev-only tuning (prints values; edit configs/retrieval.yaml)
python scripts/run_evaluation.py       # 2 chunkers x 6 configurations -> artifacts/evaluation/
python scripts/analyze_results.py      # bootstrap CIs, failure list -> artifacts/reports/analysis.json
python scripts/build_report.py         # artifacts/reports/evaluation_report.html
```

Ranking results are deterministic for a given environment (fixed SVD seed, stable sorts).
Latency numbers vary with hardware.
