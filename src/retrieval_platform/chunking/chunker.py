"""Chunkers. Both keep character offsets into the normalized document text so
every chunk can be traced back to its exact source location.

- FixedChunker: sliding window of N words with overlap, ignoring structure.
- StructureChunker: one chunk per section; long sections are split on paragraph
  boundaries (then sentence boundaries) up to max_words. Small trailing pieces
  are merged into the previous chunk.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..common.schemas import ChunkRecord, ParsedDocument, SectionSpan, section_key
from ..common.text import sha256_text, slugify

_WORD = re.compile(r"\S+")
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9'\"(%])")


@dataclass
class _Piece:
    start: int
    end: int


def _words(text: str, start: int, end: int) -> list[re.Match]:
    return list(_WORD.finditer(text, start, end))


def _section_for(doc: ParsedDocument, start: int, end: int) -> SectionSpan:
    best, best_ov = doc.sections[0], -1
    for s in doc.sections:
        ov = min(end, s.char_end) - max(start, s.char_start)
        if ov > best_ov:
            best, best_ov = s, ov
    return best


def _covered_sections(doc: ParsedDocument, start: int, end: int, primary: SectionSpan) -> list[str]:
    """Sections that make up >=30% of the chunk, or whose text is >=50% inside the chunk."""
    keys = [section_key(doc.source.document_id, primary.key_slug)]
    span = max(1, end - start)
    scored = []
    for s in doc.sections:
        ov = min(end, s.char_end) - max(start, s.char_start)
        if ov <= 0 or s is primary:
            continue
        if ov / span >= 0.3 or ov / max(1, s.char_end - s.char_start) >= 0.5:
            scored.append((ov, section_key(doc.source.document_id, s.key_slug)))
    return keys + [k for _, k in sorted(scored, reverse=True) if k not in keys]


def _index_text(doc: ParsedDocument, section_path: list[str] | None, text: str) -> str:
    head = doc.title if not section_path else f"{doc.title} > " + " > ".join(section_path)
    return f"{head}\n{text}"


class BaseChunker:
    name = "base"
    version = "v1"

    def chunk(self, doc: ParsedDocument) -> list[ChunkRecord]:  # pragma: no cover - interface
        raise NotImplementedError

    def _record(self, doc: ParsedDocument, idx: int, start: int, end: int, *, slug: str,
                with_heading_context: bool) -> ChunkRecord:
        sec = _section_for(doc, start, end)
        text = doc.text[start:end]
        src = doc.source
        return ChunkRecord(
            chunk_id=f"{src.document_id}:{slug}:chunk-{idx:03d}",
            document_id=src.document_id,
            text=text,
            index_text=_index_text(doc, sec.path if with_heading_context else None, text),
            section_path=list(sec.path),
            section_key=section_key(src.document_id, sec.key_slug),
            section_keys=_covered_sections(doc, start, end, sec),
            page_number=sec.page_number,
            char_start=start, char_end=end,
            source_uri=src.source_uri, product=src.product, version=src.version,
            document_type=src.document_type,
            content_hash=sha256_text(text),
            chunker_version=f"{self.name}-{self.version}",
        )


class FixedChunker(BaseChunker):
    name = "fixed"

    def __init__(self, size_words: int = 120, overlap_words: int = 30):
        if overlap_words >= size_words:
            raise ValueError("overlap must be smaller than chunk size")
        self.size, self.overlap = size_words, overlap_words

    def chunk(self, doc: ParsedDocument) -> list[ChunkRecord]:
        words = _words(doc.text, 0, len(doc.text))
        if not words:
            return []
        out, i, idx, step = [], 0, 0, self.size - self.overlap
        while True:
            window = words[i:i + self.size]
            out.append(self._record(doc, idx, window[0].start(), window[-1].end(), slug="fixed",
                                    with_heading_context=False))
            idx += 1
            if i + self.size >= len(words):
                break
            i += step
        return out


class StructureChunker(BaseChunker):
    name = "structure"

    def __init__(self, max_words: int = 180, min_words: int = 25):
        self.max_words, self.min_words = max_words, min_words

    def _split(self, doc: ParsedDocument, sec: SectionSpan) -> list[_Piece]:
        # Units: paragraphs, and sentences inside paragraphs that are too long.
        units: list[_Piece] = []
        for m in re.finditer(r"[^\n]+(?:\n(?!\n)[^\n]+)*", doc.text[sec.char_start:sec.char_end]):
            a, b = sec.char_start + m.start(), sec.char_start + m.end()
            if len(_words(doc.text, a, b)) <= self.max_words:
                units.append(_Piece(a, b))
                continue
            pos = a
            for sm in _SENT.finditer(doc.text, a, b):
                units.append(_Piece(pos, sm.start()))
                pos = sm.end()
            units.append(_Piece(pos, b))
        # Hard limit: a unit with no usable sentence boundary is cut into word windows.
        bounded: list[_Piece] = []
        for u in units:
            ws = _words(doc.text, u.start, u.end)
            if len(ws) <= self.max_words:
                bounded.append(u)
                continue
            for i in range(0, len(ws), self.max_words):
                part = ws[i:i + self.max_words]
                bounded.append(_Piece(part[0].start(), part[-1].end()))
        units = [u for u in bounded if u.end > u.start]
        # Greedy packing of units up to max_words.
        pieces: list[_Piece] = []
        cur: _Piece | None = None
        cur_words = 0
        for u in units:
            n = len(_words(doc.text, u.start, u.end))
            if cur is not None and cur_words + n > self.max_words:
                pieces.append(cur)
                cur, cur_words = None, 0
            cur = _Piece(u.start, u.end) if cur is None else _Piece(cur.start, u.end)
            cur_words += n
        if cur is not None:
            if pieces and cur_words < self.min_words:
                pieces[-1] = _Piece(pieces[-1].start, cur.end)
            else:
                pieces.append(cur)
        return pieces

    def chunk(self, doc: ParsedDocument) -> list[ChunkRecord]:
        out = []
        for sec in doc.sections:
            slug = slugify(sec.path[-1])
            for idx, p in enumerate(self._split(doc, sec)):
                rec = self._record(doc, idx, p.start, p.end, slug=slug, with_heading_context=True)
                rec.section_path = list(sec.path)
                rec.section_key = section_key(doc.source.document_id, sec.key_slug)
                rec.section_keys = [rec.section_key]
                out.append(rec)
        return out


def make_chunker(cfg: dict, name: str | None = None) -> BaseChunker:
    name = name or cfg.get("default", "structure")
    params = cfg.get(name, {})
    if name == "fixed":
        return FixedChunker(params.get("size_words", 120), params.get("overlap_words", 30))
    if name == "structure":
        return StructureChunker(params.get("max_words", 180), params.get("min_words", 25))
    raise ValueError(f"unknown chunker {name}")
