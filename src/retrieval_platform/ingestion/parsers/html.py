"""HTML parser: keeps headings, paragraphs, list items, preformatted blocks and tables;
drops navigation, scripts, styles, headers and footers."""
from __future__ import annotations

from bs4 import BeautifulSoup

from ...common.schemas import ParsedDocument, SourceDocument
from .base import DocumentBuilder

_DROP = ["script", "style", "nav", "footer", "header", "noscript", "aside", "form"]


def parse_html(source: SourceDocument, data: bytes) -> ParsedDocument:
    soup = BeautifulSoup(data, "html.parser")
    for tag in soup(_DROP):
        tag.decompose()
    b = DocumentBuilder(source)
    if soup.title and soup.title.string:
        b.title = soup.title.string.strip()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    for el in root.find_all(["h1", "h2", "h3", "h4", "p", "li", "pre", "table"]):
        if el.find_parent(["table", "pre"]) is not None and el.name not in ("table", "pre"):
            continue
        if el.name == "li" and el.find_parent("li") is not None:
            continue
        name = el.name
        if name in ("h1", "h2", "h3", "h4"):
            b.heading(int(name[1]), el.get_text(" "))
        elif name == "pre":
            b.paragraph(el.get_text(), code=True)
        elif name == "table":
            rows = []
            for tr in el.find_all("tr"):
                cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
                if any(cells):
                    rows.append(" | ".join(cells))
            if rows:
                b.paragraph("\n".join(rows), code=True)
        else:
            b.paragraph(el.get_text(" "))
    return b.build()
