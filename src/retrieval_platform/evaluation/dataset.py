"""Golden query dataset loading and validation."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from ..common.text import sha256_text

VALID_SPLITS = {"dev", "test"}


@dataclass
class GoldenQuery:
    query_id: str
    query: str
    category: str
    query_form: str
    has_acronym: bool
    difficulty: str
    split: str
    relevant: dict[str, int]
    filters: dict = field(default_factory=dict)

    @property
    def doc_family(self) -> str:
        first = max(self.relevant, key=self.relevant.get)
        return first.split("-", 1)[0] if first.split("-", 1)[0] in {"r500", "s300", "w20"} else "general"


def load(path: Path) -> tuple[list[GoldenQuery], str]:
    """Return (queries, dataset_version) where version is a hash of the file contents."""
    raw = Path(path).read_text(encoding="utf-8")
    qs = []
    for line_no, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        d = json.loads(line)
        qs.append(GoldenQuery(query_id=d["query_id"], query=d["query"], category=d["category"],
                              query_form=d["query_form"], has_acronym=bool(d["has_acronym"]),
                              difficulty=d["difficulty"], split=d["split"], relevant=d["relevant"],
                              filters=d.get("filters") or {}))
    return qs, f"{Path(path).stem}@{sha256_text(raw)[7:19]}"


def validate(queries: list[GoldenQuery], known_section_keys: set[str]) -> list[str]:
    """Return a list of problems (empty if the dataset is consistent with the corpus)."""
    problems = []
    ids = [q.query_id for q in queries]
    if len(ids) != len(set(ids)):
        problems.append("duplicate query_id values")
    for q in queries:
        if q.split not in VALID_SPLITS:
            problems.append(f"{q.query_id}: invalid split {q.split}")
        if not q.relevant:
            problems.append(f"{q.query_id}: no relevant items")
        for key, g in q.relevant.items():
            if key not in known_section_keys:
                problems.append(f"{q.query_id}: unknown section key {key}")
            if g not in (1, 2):
                problems.append(f"{q.query_id}: grade must be 1 or 2, got {g}")
        if not any(g == 2 for g in q.relevant.values()):
            problems.append(f"{q.query_id}: needs at least one grade-2 item")
    return problems
