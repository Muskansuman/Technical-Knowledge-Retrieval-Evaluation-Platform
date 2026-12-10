"""Structured JSON logging. Raw queries are NOT logged by default: only a
salted fingerprint and the length (set TKR_LOG_QUERIES=true to opt in)."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import sys
from datetime import datetime, timezone

_SALT = os.environ.get("TKR_LOG_SALT", "local-dev-salt")


def query_fingerprint(q: str) -> str:
    return hashlib.sha256((_SALT + q).encode()).hexdigest()[:16]


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                   "level": record.levelname, "logger": record.name, "event": record.getMessage()}
        payload.update(getattr(record, "extra", {}) or {})
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(f"tkr.{name}")
    if not logging.getLogger("tkr").handlers:
        h = logging.StreamHandler(sys.stderr)
        h.setFormatter(JsonFormatter())
        root = logging.getLogger("tkr")
        root.addHandler(h)
        root.setLevel(os.environ.get("TKR_LOG_LEVEL", "WARNING"))
        root.propagate = False
    return logger
