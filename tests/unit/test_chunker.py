import pytest

from retrieval_platform.chunking.chunker import FixedChunker, StructureChunker, make_chunker
from retrieval_platform.common.schemas import SourceDocument
from retrieval_platform.ingestion.parsers import parse


def _doc(n_words_per_section=(50, 400, 10)):
    md = "# Guide\n\n"
    for i, n in enumerate(n_words_per_section):
        body = " ".join(f"w{i}x{j}." if j % 15 == 14 else f"w{i}x{j}" for j in range(n))
        md += f"## Section {i}\n\n{body}\n\n"
    src = SourceDocument(document_id="d1", source_uri="s/d1.md", path="", format="md", title="Guide",
                         product="p", version="1", updated_at="2026-01-01")
    return parse(src, md.encode())


def test_structure_chunks_never_cross_sections_and_respect_max_words():
    doc = _doc()
    chunks = StructureChunker(max_words=120, min_words=20).chunk(doc)
    for c in chunks:
        sec = next(s for s in doc.sections if s.path == c.section_path)
        assert sec.char_start <= c.char_start < c.char_end <= sec.char_end
        assert doc.text[c.char_start:c.char_end] == c.text
        assert len(c.text.split()) <= 120 + 20  # a merged tail may exceed by < min_words
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    long_section = [c for c in chunks if c.section_path == ["Section 1"]]
    assert len(long_section) >= 3
    assert all(c.index_text.startswith("Guide > Section") for c in chunks)


def test_small_trailing_piece_is_merged():
    doc = _doc((130,))
    chunks = StructureChunker(max_words=120, min_words=25).chunk(doc)
    assert len(chunks) == 1


def test_fixed_chunks_overlap_and_cover_text():
    doc = _doc()
    chunks = FixedChunker(size_words=100, overlap_words=20).chunk(doc)
    words = doc.text.split()
    assert chunks[0].text.split()[:5] == words[:5]
    assert chunks[-1].text.split()[-1] == words[-1]
    for a, b in zip(chunks, chunks[1:]):
        assert a.text.split()[-20:] == b.text.split()[:20]
    straddling = [c for c in chunks if len(c.section_keys) > 1]
    assert straddling, "a window spanning a section boundary should cover two sections"


def test_fixed_rejects_bad_overlap_and_factory():
    with pytest.raises(ValueError):
        FixedChunker(10, 10)
    assert make_chunker({"fixed": {"size_words": 50, "overlap_words": 5}}, "fixed").size == 50
    with pytest.raises(ValueError):
        make_chunker({}, "nope")


def test_chunk_hash_and_version_recorded():
    c = StructureChunker().chunk(_doc())[0]
    assert c.content_hash.startswith("sha256:") and c.chunker_version == "structure-v1"
