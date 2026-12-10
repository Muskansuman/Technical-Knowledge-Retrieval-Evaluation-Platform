from __future__ import annotations

from ...common.schemas import ParsedDocument, SourceDocument
from .html import parse_html
from .markdown import parse_markdown
from .pdf import parse_pdf

PARSERS = {"pdf": parse_pdf, "html": parse_html, "htm": parse_html, "md": parse_markdown,
           "markdown": parse_markdown}


class UnsupportedFormatError(ValueError):
    pass


def parse(source: SourceDocument, data: bytes) -> ParsedDocument:
    fn = PARSERS.get(source.format.lower())
    if fn is None:
        raise UnsupportedFormatError(f"unsupported format: {source.format}")
    return fn(source, data)


__all__ = ["parse", "UnsupportedFormatError", "PARSERS"]
