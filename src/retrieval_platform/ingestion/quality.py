"""Document quality checks run after parsing and before indexing."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..common.schemas import ParsedDocument

REQUIRED_METADATA = ("document_id", "source_uri", "title", "product", "version", "updated_at")


@dataclass
class QualityReport:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict = field(default_factory=dict)


def check_document(doc: ParsedDocument, *, min_chars: int = 200, max_replacement_ratio: float = 0.01,
                   known_hashes: dict[str, str] | None = None, content_hash: str | None = None) -> QualityReport:
    errors, warnings = [], list(doc.warnings)
    n = len(doc.text)
    if n == 0:
        errors.append("empty document: no text extracted")
    elif n < min_chars:
        errors.append(f"near-empty document: {n} chars < {min_chars}")
    if doc.text and doc.text.count("�") / max(n, 1) > max_replacement_ratio:
        errors.append("garbled extraction: too many replacement characters")
    if not doc.sections:
        errors.append("no sections detected")
    missing = [k for k in REQUIRED_METADATA if not (getattr(doc.source, k, "") or (k == "title" and doc.title))]
    if missing:
        errors.append(f"missing required metadata: {', '.join(missing)}")
    leafs = [s.key_slug for s in doc.sections]
    dupes = {s for s in leafs if leafs.count(s) > 1}
    if dupes:
        warnings.append(f"duplicate section headings: {sorted(dupes)}")
    if known_hashes and content_hash:
        for other_id, h in known_hashes.items():
            if h == content_hash and other_id != doc.source.document_id:
                errors.append(f"duplicate content of document {other_id}")
    return QualityReport(ok=not errors, errors=errors, warnings=warnings,
                         stats={"chars": n, "sections": len(doc.sections)})
