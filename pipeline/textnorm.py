"""Shared text normalization for OR Insight (skill `text-normalization`).

ONE implementation, standard library only. It is imported by the build
pipeline (NLTK + spaCy stages, data generation) and copied verbatim to
``site/py/textnorm.py`` by the build so the Pyodide live analyzer runs the
exact same code in the browser.

Three views of every comment:

* ``clean(text)``      display text: FDA redactions stripped, whitespace collapsed.
                       Entity character offsets (spaCy) refer to this string.
* ``spacy_text(text)`` same length as ``clean(text)``; sentence-cased when the
                       text is mostly UPPERCASE (MAUDE style) so the tagger,
                       parser and NER behave. Offsets stay identical.
* ``normalize(text)``  NLTK/VADER view: ``OR 4`` -> ``or_room_4``, ``OR`` ->
                       ``operating_room`` (case-sensitive, *before* any
                       lowercasing), abbreviations, size tokens. Original case
                       kept so VADER still sees CAPS emphasis.
"""
from __future__ import annotations

import re

__all__ = [
    "REDACTION_RE",
    "ABBREVIATIONS",
    "clean",
    "is_mostly_upper",
    "spacy_text",
    "normalize",
    "strip_boilerplate",
]

REDACTION_RE = re.compile(r"\(b\)\s?\(\d\)", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")
_OR_ROOM_RE = re.compile(r"\bOR[ -]?(\d{1,2})\b")
_OR_RE = re.compile(r"\bOR\b")  # uppercase only, on purpose: "or" stays a conjunction
_OR_CAPS_ROOM_RE = re.compile(r"\b((?:IN|THE|TO|FROM|INTO)\s+)OR\b")
_SIZE_RE = re.compile(r"\b(\d)-0\b")          # 3-0 suture -> size_3_0
_HASH_SIZE_RE = re.compile(r"#\s?(\d{1,2})\b")  # #10 blade -> no_10 blade

# Case-sensitive abbreviation map applied with word boundaries (order matters:
# multi-word entries first). Values are single underscore-joined tokens so the
# NLTK tokenizer keeps them whole.
ABBREVIATIONS: list[tuple[str, str]] = [
    (r"\blap chole\b", "laparoscopic_cholecystectomy"),
    (r"\bLap chole\b", "laparoscopic_cholecystectomy"),
    (r"\bSPD\b", "sterile_processing"),
    (r"\bTKA\b", "total_knee_arthroplasty"),
    (r"\bTHA\b", "total_hip_arthroplasty"),
    (r"\bCABG\b", "coronary_bypass"),
    (r"\bTURP\b", "transurethral_resection"),
    (r"\bESU\b", "electrosurgical_unit"),
    (r"\bCRNA\b", "nurse_anesthetist"),
    (r"\b[Pp]t\b", "patient"),
]
_ABBREV_RES = [(re.compile(p), r) for p, r in ABBREVIATIONS]

# MAUDE boilerplate sentences that inflate counts (matched case-insensitively).
BOILERPLATE = [
    r"it was reported that\s*",
    r"the device was not returned(?: for evaluation)?\.?",
    r"(?:the )?investigation is ongoing\.?",
    r"if information is obtained that was not available for the initial report, a follow-up report will be filed\.?",
]
_BOILER_RES = [re.compile(p, re.IGNORECASE) for p in BOILERPLATE]


def clean(text: str) -> str:
    """Strip FDA redaction tokens and collapse whitespace (display text)."""
    text = REDACTION_RE.sub(" ", text or "")
    return _WS_RE.sub(" ", text).strip()


def is_mostly_upper(text: str, threshold: float = 0.6) -> bool:
    """True when >= ``threshold`` of the letters are uppercase."""
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 12:
        return False
    return sum(c.isupper() for c in letters) / len(letters) >= threshold


def spacy_text(text: str) -> str:
    """Return ``clean(text)``, sentence-cased if mostly uppercase.

    The result always has the same length as ``clean(text)`` so character
    offsets computed on it are valid for the display text.
    """
    base = clean(text)
    if not is_mostly_upper(base):
        return base
    out = []
    start_of_sentence = True
    for ch in base.lower():
        if start_of_sentence and ch.isalpha():
            out.append(ch.upper())
            start_of_sentence = False
        else:
            out.append(ch)
        if ch in ".!?":
            start_of_sentence = True
    # Keep "OR" room references uppercase so they still read as rooms.
    s = "".join(out)
    s = re.sub(r"\b[Oo]r (\d{1,2})\b", lambda m: "OR " + m.group(1), s)
    return s


def strip_boilerplate(text: str) -> tuple[str, int]:
    """Remove known MAUDE boilerplate phrases. Returns (text, n_removed)."""
    removed = 0
    for rx in _BOILER_RES:
        text, n = rx.subn(" ", text)
        removed += n
    return _WS_RE.sub(" ", text).strip(), removed


def normalize(text: str) -> str:
    """NLTK/VADER view of a comment (original case preserved).

    Order (skill `text-normalization`): redactions -> whitespace ->
    ``OR 4`` -> ``or_room_4`` -> ``OR`` -> ``operating_room`` ->
    abbreviations -> size tokens.
    """
    text = clean(text)
    text = _OR_ROOM_RE.sub(r"or_room_\1", text)
    if is_mostly_upper(text):
        # ALL CAPS: "OR" is usually the conjunction; treat as room only after a preposition/article.
        text = _OR_CAPS_ROOM_RE.sub(r"\1operating_room", text)
    else:
        text = _OR_RE.sub("operating_room", text)
    for rx, repl in _ABBREV_RES:
        text = rx.sub(repl, text)
    text = _SIZE_RE.sub(r"size_\1_0", text)
    text = _HASH_SIZE_RE.sub(r"no_\1", text)
    return text
