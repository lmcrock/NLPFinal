"""Ethics / privacy scan shared by the data generator, the build and QA tests.

Skill `data-ethics-privacy`: no PHI-like patterns and no "failure rate"
wording anywhere in published text. Owner: data-engineer (Dex); QA (Vera)
runs it over every published file in ``tests/test_ethics.py``.
"""
from __future__ import annotations

import re

PHI_PATTERNS: dict[str, re.Pattern] = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "phone": re.compile(r"\b(?:\(\d{3}\)\s?|\d{3}[-.\s])\d{3}[-.\s]\d{4}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "mrn_like_digits": re.compile(r"\b(?:MRN|mrn|record\s*(?:no|number|#))\b|\b\d{7,}\b"),
    "dob": re.compile(r"\b(?:DOB|D\.O\.B\.|date of birth|born on)\b", re.IGNORECASE),
    "slash_date": re.compile(r"\b\d{1,2}/\d{1,2}/(?:19|20)\d{2}\b"),
    "age_tied": re.compile(r"\b\d{1,3}[- ](?:year|yr)s?[- ]old\b", re.IGNORECASE),
}
BANNED_PHRASES = re.compile(r"\b(?:failure|defect)\s+rates?\b|\bsafer device\b|\bworse device\b", re.IGNORECASE)


def scan_text(text: str) -> list[str]:
    """Return the names of every PHI pattern / banned phrase found in ``text``."""
    hits = [name for name, rx in PHI_PATTERNS.items() if rx.search(text)]
    if BANNED_PHRASES.search(text):
        hits.append("banned_wording")
    return hits
