"""Markdown parser: ATX headings, paragraphs, lists and fenced code blocks."""
from __future__ import annotations

import re

from ...common.schemas import ParsedDocument, SourceDocument
from .base import DocumentBuilder

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE = re.compile(r"^(```|~~~)")


def parse_markdown(source: SourceDocument, data: bytes) -> ParsedDocument:
    text = data.decode("utf-8", errors="replace")
    b = DocumentBuilder(source)
    para: list[str] = []
    code: list[str] | None = None

    def flush():
        if para:
            b.paragraph("\n".join(para))
            para.clear()

    for line in text.splitlines():
        if code is not None:
            if _FENCE.match(line.strip()):
                b.paragraph("\n".join(code), code=True)
                code = None
            else:
                code.append(line)
            continue
        if _FENCE.match(line.strip()):
            flush()
            code = []
            continue
        m = _HEADING.match(line)
        if m:
            flush()
            b.heading(len(m.group(1)), m.group(2))
        elif not line.strip():
            flush()
        else:
            para.append(re.sub(r"^\s*([-*+]|\d+\.)\s+", "", line))
    flush()
    if code is not None:  # unterminated fence
        b.paragraph("\n".join(code), code=True)
        b.warnings.append("unterminated code fence")
    return b.build()
