"""Rule-based query rewriting (no LLM dependency).

Produces up to three variants; the original query is always kept first:
  1. original
  2. acronym-expanded: known acronyms are followed by their expansion
     ("DPD timeout" -> "DPD dead peer detection timeout")
  3. vocabulary-mapped: user phrasing mapped to documentation phrasing
     ("wifi keeps dropping" -> "wireless keeps dropping") and identifier
     normalisation ("alm 1007" -> "ALM-1007", "err disabled" -> "err-disabled")

Rewrites only add search terms. They never touch filters or access control:
those are applied by the retrieval service independently of the query text.
The glossary is configs/glossary.yaml and was written from general
networking vocabulary, then reviewed against the DEV split only.
"""
from __future__ import annotations

import re


class QueryRewriter:
    def __init__(self, glossary: dict):
        self.acronyms = {k.lower(): v for k, v in (glossary.get("acronyms") or {}).items()}
        self.synonyms = [(re.compile(r"\b" + re.escape(k) + r"\b", re.I), v)
                         for k, v in (glossary.get("synonyms") or {}).items()]
        self.id_patterns = [(re.compile(p["pattern"], re.I), p["replace"])
                            for p in (glossary.get("identifier_patterns") or [])]

    def expand_acronyms(self, q: str) -> str:
        out, changed = [], False
        for tok in q.split():
            out.append(tok)
            key = re.sub(r"[^\w.+/-]", "", tok).lower()
            if key in self.acronyms and self.acronyms[key].lower() not in q.lower():
                out.append(f"({self.acronyms[key]})")
                changed = True
        return " ".join(out) if changed else q

    def map_vocabulary(self, q: str) -> str:
        out = q
        for pat, rep in self.id_patterns:
            out = pat.sub(rep, out)
        for pat, rep in self.synonyms:
            out = pat.sub(rep, out)
        return out

    def rewrite(self, query: str) -> list[str]:
        variants = [query]
        for v in (self.expand_acronyms(query), self.map_vocabulary(self.expand_acronyms(query))):
            if v not in variants:
                variants.append(v)
        return variants
