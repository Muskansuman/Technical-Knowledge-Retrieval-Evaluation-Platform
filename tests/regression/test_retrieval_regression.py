"""Golden-set checks: dataset consistency and quality regression against the saved baseline."""
from __future__ import annotations

import json

import pytest

from retrieval_platform.common.config import REPO_ROOT, Settings
from retrieval_platform.common.schemas import section_key
from retrieval_platform.evaluation import dataset, regression, runner
from retrieval_platform.ingestion.parsers import parse


@pytest.fixture(scope="module")
def golden():
    s = Settings()
    return dataset.load(s.data_dir / s.evaluation()["golden_set"])


def test_golden_set_labels_match_corpus(shared_platform, golden):
    queries, _ = golden
    srcs, _ = shared_platform.connector.discover()
    keys = {section_key(s.document_id, sp.key_slug) for s in srcs
            for sp in parse(s, shared_platform.connector.read(s)).sections}
    assert dataset.validate(queries, keys) == []
    assert {q.split for q in queries} == {"dev", "test"}


@pytest.mark.slow
def test_no_quality_regression_against_baseline(shared_platform, golden):
    s = Settings()
    reg = s.evaluation()["regression"]
    path = REPO_ROOT / reg["baseline"]
    if not path.exists():
        pytest.skip("no baseline saved yet (run scripts/run_evaluation.py --update-baseline)")
    queries, version = golden
    baseline = json.loads(path.read_text())
    if baseline.get("dataset_version") != version:
        pytest.fail(f"golden set changed ({baseline.get('dataset_version')} -> {version}); review and update baseline")
    cfg = next(c for c in runner.EXPERIMENTS if c.name == reg["config"])
    current = runner.run(shared_platform.service, queries, cfg, depth=s.evaluation()["retrieval_depth"],
                         splits=(reg["split"],))
    cmp = regression.compare(current, baseline, reg["max_drop"], reg["split"])
    assert cmp["passed"], json.dumps(cmp["checks"], indent=1) + "\nworst: " + json.dumps(cmp["changed_queries"][:3])
