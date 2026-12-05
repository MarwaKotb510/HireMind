"""Clean model text before it reaches the page (fix log: display bugs seen in TC-02, 03, 04, 13, 27, 40).

The model sometimes leaks internal evidence codes (not_yet_evidenced), literal "\\n" sequences,
markdown markers (**) and citation leftovers such as "(see,,)". The page shows plain text, so remove them here.
"""
from __future__ import annotations

import re

_EVIDENCE = {
    "en": (("partially demonstrated", "partially demonstrated"),
           ("not yet evidenced", "not yet evidenced"),
           ("demonstrated", "demonstrated")),
    "ar": (("partially demonstrated", "ظاهر جزئيًا"),
           ("not yet evidenced", "لسه مفيش دليل عليه"),
           ("demonstrated", "ظاهر بوضوح")),
}
_CODE = re.compile(r"\b(partially[_ ]demonstrated|not[_ ]yet[_ ]evidenced|demonstrated)\b", re.I)


def _evidence_word(match: re.Match, lang: str) -> str:
    key = match.group(1).lower().replace("_", " ")
    for code, word in _EVIDENCE[lang]:
        if key == code:
            return word
    return match.group(0)


def clean_text(text: str, lang: str = "en") -> str:
    """lang is 'ar' or 'en'. In English only the underscore codes are rewritten; in Arabic the English labels too."""
    if not text:
        return text
    lang = "ar" if lang == "ar" else "en"
    t = text.replace("\\r\\n", "\n").replace("\\n", "\n")                 # literal backslash-n  ->  real line break
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t, flags=re.S)                     # **bold**  ->  bold
    t = t.replace("**", "")
    t = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", t)                            # "# heading"  ->  heading
    t = re.sub(r"\(\s*see[\s,;.]*\)", "", t, flags=re.I)                   # "(see,,)" citation leftovers
    t = re.sub(r"\(\s*[,;.\s]*\)", "", t)                                  # empty brackets
    if lang == "ar":
        t = _CODE.sub(lambda m: _evidence_word(m, "ar"), t)
    else:
        t = re.sub(r"\b(partially_demonstrated|not_yet_evidenced)\b",
                   lambda m: _evidence_word(m, "en"), t, flags=re.I)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()
