"""Local filesystem connector.

Only files listed in the directory's manifest.json are treated as approved
sources; anything else in the folder is ignored and reported. This is the
'approved sources' control from the security section of the README.
"""
from __future__ import annotations

import json
from pathlib import Path

from ...common.schemas import SourceDocument

ALLOWED_EXTENSIONS = {".pdf": "pdf", ".html": "html", ".htm": "html", ".md": "md", ".markdown": "md"}


class LocalManifestConnector:
    def __init__(self, root: Path, manifest_name: str = "manifest.json", max_file_bytes: int = 20_000_000):
        self.root = Path(root)
        self.manifest_path = self.root / manifest_name
        self.max_file_bytes = max_file_bytes

    def _manifest(self) -> list[dict]:
        with open(self.manifest_path, encoding="utf-8") as f:
            return json.load(f)

    def discover(self) -> tuple[list[SourceDocument], list[str]]:
        """Return (approved sources, warnings)."""
        warnings: list[str] = []
        sources: list[SourceDocument] = []
        listed = set()
        for entry in self._manifest():
            rel = entry["source_uri"].split("/", 1)[-1]
            path = (self.root / rel).resolve()
            if self.root.resolve() not in path.parents:
                warnings.append(f"{entry['document_id']}: path escapes source root, skipped")
                continue
            listed.add(path)
            fmt = ALLOWED_EXTENSIONS.get(path.suffix.lower())
            if fmt is None:
                warnings.append(f"{entry['document_id']}: unsupported extension {path.suffix}")
                continue
            sources.append(SourceDocument(
                document_id=entry["document_id"], source_uri=entry["source_uri"], path=str(path), format=fmt,
                title=entry.get("title", ""), product=entry.get("product", ""), version=entry.get("version", ""),
                document_type=entry.get("document_type", ""), published_at=entry.get("published_at", ""),
                updated_at=entry.get("updated_at", ""), access_groups=entry.get("access_groups", ["public"]),
            ))
        for p in self.root.iterdir():
            if p.is_file() and p.name != self.manifest_path.name and p.resolve() not in listed:
                warnings.append(f"unlisted file ignored: {p.name}")
        return sources, warnings

    def read(self, source: SourceDocument) -> bytes:
        path = Path(source.path)
        size = path.stat().st_size
        if size > self.max_file_bytes:
            raise ValueError(f"file too large: {size} bytes > {self.max_file_bytes}")
        return path.read_bytes()
