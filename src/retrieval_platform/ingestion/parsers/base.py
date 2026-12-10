"""Shared helper that assembles parsed blocks into normalized text with section spans."""
from __future__ import annotations

from dataclasses import dataclass, field

from ...common.schemas import ParsedDocument, SectionSpan, SourceDocument
from ..normalizer import normalize_code, normalize_inline


@dataclass
class _Pending:
    path: list[str]
    page: int | None
    blocks: list[str] = field(default_factory=list)


class DocumentBuilder:
    """Collects (heading level, text) events and produces a ParsedDocument.

    Level 1 is the document title. Levels 2 and 3 open sections. A heading with
    no body of its own (e.g. an H2 that only groups H3s) contributes to the
    path of its children but is not emitted as an empty section.
    """

    def __init__(self, source: SourceDocument):
        self.source = source
        self.title = ""
        self._stack: list[str] = []
        self._sections: list[_Pending] = []
        self._current: _Pending | None = None
        self.warnings: list[str] = []

    def heading(self, level: int, text: str, page: int | None = None) -> None:
        text = normalize_inline(text)
        if not text:
            return
        if level <= 1:
            if not self.title:
                self.title = text
            return
        depth = level - 2  # H2 -> 0, H3 -> 1, H4 -> 2
        self._stack = self._stack[:depth] + [text]
        self._current = _Pending(path=list(self._stack), page=page)
        self._sections.append(self._current)

    def paragraph(self, text: str, page: int | None = None, *, code: bool = False) -> None:
        text = normalize_code(text) if code else normalize_inline(text)
        if not text:
            return
        if self._current is None:  # body text before the first section heading
            self._current = _Pending(path=["Introduction"], page=page)
            self._sections.append(self._current)
        self._current.blocks.append(text)

    def build(self) -> ParsedDocument:
        parts: list[str] = []
        spans: list[SectionSpan] = []
        offset = 0
        for sec in self._sections:
            if not sec.blocks:
                continue
            block = sec.path[-1] + "\n" + "\n\n".join(sec.blocks)
            if parts:
                offset += 2  # the "\n\n" separator
            spans.append(SectionSpan(path=sec.path, char_start=offset, char_end=offset + len(block),
                                     page_number=sec.page))
            parts.append(block)
            offset += len(block)
        text = "\n\n".join(parts)
        title = self.title or self.source.title or self.source.document_id
        return ParsedDocument(source=self.source, title=title, text=text, sections=spans,
                              warnings=self.warnings)
