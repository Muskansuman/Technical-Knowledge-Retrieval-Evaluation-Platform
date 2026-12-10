from pathlib import Path

import pytest

from corpus_content import DOCS
from retrieval_platform.common.schemas import SourceDocument
from retrieval_platform.ingestion.connectors.local import LocalManifestConnector
from retrieval_platform.ingestion.parsers import UnsupportedFormatError, parse
from retrieval_platform.ingestion.quality import check_document

ROOT = Path(__file__).resolve().parents[2]


def _src(fmt: str, doc_id: str = "t") -> SourceDocument:
    return SourceDocument(document_id=doc_id, source_uri=f"x/{doc_id}.{fmt}", path="", format=fmt, title="T",
                          product="p", version="1", updated_at="2026-01-01")


@pytest.mark.parametrize("doc", DOCS, ids=[d["id"] for d in DOCS])
def test_every_sample_document_round_trips_exactly(doc):
    """Parsed section text and heading paths must equal the authored source, for PDF, HTML and MD."""
    conn = LocalManifestConnector(ROOT / "data" / "sample_docs")
    src = next(s for s in conn.discover()[0] if s.document_id == doc["id"])
    parsed = parse(src, conn.read(src))
    assert parsed.title == doc["title"]
    assert [s.path for s in parsed.sections] == [p for p, _ in doc["sections"]]
    for (path, body), span in zip(doc["sections"], parsed.sections):
        assert parsed.text[span.char_start:span.char_end] == path[-1] + "\n" + body
    if doc["format"] == "pdf":
        assert all(s.page_number and s.page_number >= 1 for s in parsed.sections)
    assert check_document(parsed).ok


def test_markdown_code_blocks_and_lists():
    md = b"# Title\n\n## Setup\n\n- step one\n- step two\n\n```\nset a = 1\n  indented\n```\n"
    d = parse(_src("md"), md)
    assert d.title == "Title"
    assert "step one\nstep two" not in d.text  # list lines are joined into one paragraph
    assert "set a = 1\n  indented" in d.text


def test_html_drops_navigation_and_keeps_tables():
    html = (b"<html><body><nav>Home Search</nav><main><h1>T</h1><h2>Ports</h2><p>Text here.</p>"
            b"<table><tr><th>Port</th><th>Speed</th></tr><tr><td>1</td><td>10G</td></tr></table></main>"
            b"<footer>copyright</footer></body></html>")
    d = parse(_src("html"), html)
    assert "Home Search" not in d.text and "copyright" not in d.text
    assert "Port | Speed\n1 | 10G" in d.text


def test_unsupported_format_raises():
    with pytest.raises(UnsupportedFormatError):
        parse(_src("docx"), b"")


def test_quality_rejects_empty_and_garbled():
    empty = parse(_src("md"), b"# Only a title\n")
    assert not check_document(empty).ok
    garbled = parse(_src("md"), ("# T\n\n## S\n\n" + "�" * 300).encode())
    rep = check_document(garbled)
    assert not rep.ok and any("garbled" in e for e in rep.errors)


def test_corrupt_pdf_raises():
    with pytest.raises(Exception):
        parse(_src("pdf"), b"%PDF-1.7 not really a pdf")
