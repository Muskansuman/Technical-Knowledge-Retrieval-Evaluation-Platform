"""API authentication.

- Admin endpoints (ingest, reindex, delete, evaluate) need header X-API-Key equal
  to TKR_ADMIN_API_KEY. If that variable is unset the endpoints are disabled (503),
  so a forgotten key never leaves them open.
- Retrieval: callers are anonymous ('public' group) unless they present a key
  listed in TKR_API_KEYS, formatted 'key1:groupA,groupB;key2:groupC'. Groups come
  from the server-side key mapping, never from a client-supplied header.
"""
from __future__ import annotations

import hmac
import os

from fastapi import Header, HTTPException, Request


def _key_groups() -> dict[str, list[str]]:
    out = {}
    for item in filter(None, (os.environ.get("TKR_API_KEYS") or "").split(";")):
        key, _, groups = item.partition(":")
        if key:
            out[key.strip()] = [g.strip() for g in groups.split(",") if g.strip()] or ["public"]
    return out


def caller_groups(x_api_key: str | None = Header(default=None)) -> list[str]:
    if not x_api_key:
        return ["public"]
    for key, groups in _key_groups().items():
        if hmac.compare_digest(key, x_api_key):
            return sorted(set(groups) | {"public"})
    raise HTTPException(status_code=401, detail="invalid API key")


def require_admin(request: Request, x_api_key: str | None = Header(default=None)) -> None:
    expected = request.app.state.platform.settings.admin_api_key
    if not expected:
        raise HTTPException(status_code=503, detail="admin endpoints disabled: TKR_ADMIN_API_KEY not configured")
    if not x_api_key or not hmac.compare_digest(expected, x_api_key):
        raise HTTPException(status_code=401, detail="admin API key required")
