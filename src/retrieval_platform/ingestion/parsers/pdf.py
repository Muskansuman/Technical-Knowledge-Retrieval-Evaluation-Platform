"""PDF parser using PyMuPDF.

Headings are inferred from font size: the most common size (by characters) is
body text; distinct larger sizes are ranked as H1 (title), H2 and H3. Page
numbers are recorded for each section start. Scanned (image-only) PDFs are
not OCR'd; they produce an empty document that the quality check rejects.
"""
from __future__ import annotations

from collections import Counter

import pymupdf

from ...common.schemas import ParsedDocument, SourceDocument
from .base import DocumentBuilder


def parse_pdf(source: SourceDocument, data: bytes) -> ParsedDocument:
    doc = pymupdf.open(stream=data, filetype="pdf")
    lines = []  # (page_no, size, text, block_id)
    sizes: Counter[float] = Counter()
    for pno, page in enumerate(doc, start=1):
        for bi, block in enumerate(page.get_text("dict")["blocks"]):
            for line in block.get("lines", []):
                text = "".join(s["text"] for s in line["spans"])
                if not text.strip():
                    continue
                size = round(max(s["size"] for s in line["spans"]), 1)
                sizes[size] += len(text)
                lines.append((pno, size, text, (pno, bi)))
    b = DocumentBuilder(source)
    if not lines:
        b.warnings.append("no extractable text (scanned or empty PDF?)")
        return b.build()
    body = sizes.most_common(1)[0][0]
    heading_sizes = sorted((s for s in sizes if s > body + 0.5), reverse=True)
    level_of = {s: i + 1 for i, s in enumerate(heading_sizes[:3])}  # 1=title, 2, 3

    para: list[str] = []
    para_page = None
    last_block = None

    def flush():
        nonlocal para, para_page
        if para:
            b.paragraph("\n".join(para), page=para_page)
        para, para_page = [], None

    pending_heading: list = []  # [level, text, page, block_id] - wrapped headings span several lines

    def flush_heading():
        nonlocal pending_heading
        if pending_heading:
            b.heading(pending_heading[0], pending_heading[1], page=pending_heading[2])
        pending_heading = []

    for pno, size, text, block_id in lines:
        level = level_of.get(size)
        if level is not None:
            flush()
            if pending_heading and pending_heading[0] == level and pending_heading[3] == block_id:
                pending_heading[1] += "\n" + text  # continuation of a wrapped heading
            else:
                flush_heading()
                pending_heading = [level, text, pno, block_id]
            last_block = block_id
            continue
        flush_heading()
        if block_id != last_block:
            flush()
            last_block = block_id
        if para_page is None:
            para_page = pno
        para.append(text)
    flush()
    flush_heading()
    return b.build()
