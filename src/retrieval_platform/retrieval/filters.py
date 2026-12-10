"""Metadata filter and access-control predicates applied to chunk rows.

`matches` must agree with indexing.vector_store.to_chroma_where so that vector
and keyword search filter identically (covered by tests/unit/test_filters.py).
"""
from __future__ import annotations

from ..indexing.vector_store import FILTER_FIELDS


class InvalidFilterError(ValueError):
    pass


def validate_filters(filters: dict | None) -> dict:
    if not filters:
        return {}
    out = {}
    for k, v in filters.items():
        if k not in FILTER_FIELDS:
            raise InvalidFilterError(f"unsupported filter field: {k}")
        if v in (None, "", []):
            continue
        if isinstance(v, (list, tuple, set)):
            if not all(isinstance(x, str) for x in v):
                raise InvalidFilterError(f"filter {k} values must be strings")
            out[k] = list(v)
        elif isinstance(v, str):
            out[k] = v
        else:
            raise InvalidFilterError(f"filter {k} must be a string or list of strings")
    return out


def matches(chunk: dict, filters: dict | None) -> bool:
    for k, v in (filters or {}).items():
        val = chunk.get(k)
        if isinstance(v, list):
            if val not in v:
                return False
        elif val != v:
            return False
    return True


def allowed(doc_groups: list[str], caller_groups: list[str]) -> bool:
    """Document-level authorization: caller must share at least one group."""
    return bool(set(doc_groups) & set(caller_groups))
