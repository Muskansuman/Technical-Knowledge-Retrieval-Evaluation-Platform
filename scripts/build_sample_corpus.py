"""Render the sample corpus (scripts/corpus_content.py) into PDF, HTML and Markdown.

Writes data/sample_docs/<id>.<ext> plus data/sample_docs/manifest.json, which
is the list of approved sources and their metadata read by the local
connector. Re-running produces byte-identical MD/HTML; PDFs embed no dates.

Usage: python scripts/build_sample_corpus.py [--out data/sample_docs]
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus_content import DOCS  # noqa: E402

META_KEYS = ["title", "product", "version", "document_type", "published_at", "updated_at"]


def _grouped(sections):
    """Yield (h2, h3_or_None, body) keeping H2 headers emitted once."""
    last_h2 = None
    for path, body in sections:
        h2 = path[0]
        h3 = path[1] if len(path) > 1 else None
        yield h2, h3, body, h2 != last_h2
        last_h2 = h2


def render_md(doc) -> str:
    out = [f"# {doc['title']}", ""]
    for h2, h3, body, new_h2 in _grouped(doc["sections"]):
        if new_h2:
            out += [f"## {h2}", ""]
        if h3:
            out += [f"### {h3}", ""]
        out += [body, ""]
    return "\n".join(out)


def render_html(doc) -> str:
    e = html.escape
    out = ["<!DOCTYPE html>", "<html><head><meta charset=\"utf-8\">",
           f"<title>{e(doc['title'])}</title>",
           "<style>body{font-family:sans-serif;max-width:46rem;margin:2rem auto}</style>",
           "</head><body>", "<nav><a href=\"/\">Docs home</a> | <a href=\"/search\">Search</a></nav>",
           "<main>", f"<h1>{e(doc['title'])}</h1>"]
    for h2, h3, body, new_h2 in _grouped(doc["sections"]):
        if new_h2:
            out.append(f"<h2>{e(h2)}</h2>")
        if h3:
            out.append(f"<h3>{e(h3)}</h3>")
        out.append(f"<p>{e(body)}</p>")
    out += ["</main>", "<footer>Sample documentation. CC0-1.0.</footer>", "</body></html>", ""]
    return "\n".join(out)


def render_pdf(doc, path: Path) -> None:
    import pymupdf

    body_html = render_html(doc).split("<main>")[1].split("</main>")[0]
    css = ("h1{font-size:20px;font-weight:bold} h2{font-size:15px;font-weight:bold} "
           "h3{font-size:12.5px;font-weight:bold} p{font-size:10px}")
    story = pymupdf.Story(html=body_html, user_css=css)
    writer = pymupdf.DocumentWriter(str(path))
    mediabox = pymupdf.paper_rect("a4")
    where = mediabox + (54, 54, -54, -54)
    more = 1
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
    writer.close()
    # Strip volatile metadata so the file hash is stable across builds.
    d = pymupdf.open(str(path))
    d.set_metadata({"title": doc["title"], "producer": "sample-corpus", "creator": "sample-corpus"})
    d.save(str(path) + ".tmp", garbage=3, deflate=True, no_new_id=True)
    d.close()
    Path(str(path) + ".tmp").replace(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "data" / "sample_docs"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for doc in DOCS:
        fname = f"{doc['id']}.{doc['format']}"
        target = out / fname
        if doc["format"] == "md":
            target.write_text(render_md(doc), encoding="utf-8")
        elif doc["format"] == "html":
            target.write_text(render_html(doc), encoding="utf-8")
        elif doc["format"] == "pdf":
            render_pdf(doc, target)
        entry = {"document_id": doc["id"], "source_uri": f"sample_docs/{fname}",
                 **{k: doc[k] for k in META_KEYS}, "access_groups": ["public"]}
        manifest.append(entry)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(manifest)} documents to {out}")


if __name__ == "__main__":
    main()
