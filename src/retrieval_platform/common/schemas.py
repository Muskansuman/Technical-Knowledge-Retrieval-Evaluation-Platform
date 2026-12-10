"""Data contracts for documents, sections and chunks (see docs/data_contracts.md)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SourceDocument:
    """An approved source as discovered by a connector, before parsing."""

    document_id: str
    source_uri: str
    path: str
    format: str  # pdf | html | md
    title: str = ""
    product: str = ""
    version: str = ""
    document_type: str = ""
    published_at: str = ""
    updated_at: str = ""
    access_groups: list[str] = field(default_factory=lambda: ["public"])


@dataclass
class SectionSpan:
    """A heading-delimited region of the normalized document text."""

    path: list[str]
    char_start: int
    char_end: int
    page_number: int | None = None

    @property
    def key_slug(self) -> str:
        from .text import slugify

        return slugify(self.path[-1]) if self.path else "body"


@dataclass
class ParsedDocument:
    source: SourceDocument
    title: str
    text: str
    sections: list[SectionSpan]
    warnings: list[str] = field(default_factory=list)


@dataclass
class ChunkRecord:
    chunk_id: str
    document_id: str
    text: str  # passage text shown to users
    index_text: str  # text used for embedding / BM25 (adds title + heading context)
    section_path: list[str]
    section_key: str  # "<document_id>#<leaf-heading-slug>" - unit used for relevance labels
    section_keys: list[str]  # all sections substantially covered by this chunk (primary first)
    page_number: int | None
    char_start: int
    char_end: int
    source_uri: str
    product: str
    version: str
    document_type: str
    content_hash: str
    chunker_version: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def section_key(document_id: str, slug: str) -> str:
    return f"{document_id}#{slug}"
