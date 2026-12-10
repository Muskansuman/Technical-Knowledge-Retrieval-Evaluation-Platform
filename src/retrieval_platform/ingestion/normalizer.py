"""Text normalization that keeps technical tokens intact.

Rules:
- Unicode NFKC (turns PDF ligatures such as 'ﬁ' into 'fi', full-width chars into ASCII).
- Remove soft hyphens and zero-width characters; turn non-breaking spaces into spaces.
- Join wrapped lines inside a paragraph. A line ending in '-' is joined WITHOUT a
  space so 'err-' + 'disabled' stays 'err-disabled' and 'ALM-' + '1007' stays 'ALM-1007'.
- Collapse runs of spaces. Code blocks are left as-is apart from trailing whitespace.
Case, punctuation, quotes and identifiers are never changed.
"""
from __future__ import annotations

import re
import unicodedata

_ZERO_WIDTH = dict.fromkeys(map(ord, "­​‌‍﻿"), None)
_SPACES = re.compile(r"[ \t   ]+")


def normalize_inline(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_ZERO_WIDTH)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.strip() for ln in text.split("\n")]
    out = ""
    for ln in lines:
        if not ln:
            continue
        if not out:
            out = ln
        elif out.endswith("-") and not out.endswith(" -"):
            out += ln
        else:
            out += " " + ln
    return _SPACES.sub(" ", out).strip()


def normalize_code(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_ZERO_WIDTH)
    return "\n".join(ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")).strip("\n")
