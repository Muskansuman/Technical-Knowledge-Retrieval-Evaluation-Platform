"""Text utilities shared by chunking, keyword search, rewriting and reranking."""
from __future__ import annotations

import hashlib
import re
import unicodedata

_SLUG_RE = re.compile(r"[^a-z0-9]+")

# A technical token: letters/digits optionally joined by - _ . / : and an optional
# leading % (syslog mnemonics such as %PM-4-ERR_DISABLE).
_TOKEN_RE = re.compile(r"%?[a-z0-9]+(?:[._\-/:][a-z0-9]+)*")
_SPLIT_RE = re.compile(r"[._\-/:%]+")

STOPWORDS = frozenset(
    """a an and are as at be been but by can could do does for from has have how i if in into is it its
    me my of on or our so than that the their them then there these they this to too was we were what
    when where which while who why will with would you your should after before about all any also
    again just not no only same some such very get gets getting keep keeps""".split()
)


def slugify(text: str) -> str:
    return _SLUG_RE.sub("-", text.lower()).strip("-")


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _stem(tok: str) -> str:
    """Very small suffix stripper, applied to purely alphabetic tokens only so that
    identifiers such as 'alm-1007' or 'ifoutdiscards' keep their exact form."""
    if not tok.isalpha() or len(tok) <= 4:
        return tok
    for suf in ("ing", "ed", "es", "s"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 4 and not tok.endswith("ss"):
            return tok[: -len(suf)]
    return tok


def tokenize(text: str, *, keep_stopwords: bool = False) -> list[str]:
    """Lowercase, identifier-preserving tokenizer.

    Compound identifiers are emitted whole AND as their parts, so a query for
    'ALM-1007' matches exactly while 'err disabled' still matches 'err-disabled'.
    """
    text = unicodedata.normalize("NFKC", text).lower()
    out: list[str] = []
    for m in _TOKEN_RE.finditer(text):
        tok = m.group(0)
        parts = [p for p in _SPLIT_RE.split(tok) if p]
        if len(parts) > 1 or tok.startswith("%"):
            out.append(tok)
            for p in parts:
                if keep_stopwords or p not in STOPWORDS:
                    out.append(_stem(p))
        else:
            if keep_stopwords or tok not in STOPWORDS:
                out.append(_stem(tok))
    return out


def is_identifier(token: str) -> bool:
    """Heuristic: tokens that look like codes, error strings or config keys."""
    t = token.lower()
    has_digit = any(c.isdigit() for c in t)
    has_join = any(c in t for c in "-_.%/:")
    return (has_digit and any(c.isalpha() for c in t)) or (has_join and len(t) > 3) or t.startswith("%")


IDENT_RE = re.compile(r"%?[A-Za-z0-9]+(?:[._\-/:][A-Za-z0-9]+)+|[A-Z][A-Z0-9_]{3,}")


def extract_identifiers(text: str) -> list[str]:
    """Identifier-like spans in their original case (e.g. ALM-1007, NO_PROPOSAL_CHOSEN)."""
    found = []
    for m in IDENT_RE.finditer(text):
        s = m.group(0)
        if is_identifier(s) or (s.isupper() and "_" in s):
            found.append(s)
    return found
