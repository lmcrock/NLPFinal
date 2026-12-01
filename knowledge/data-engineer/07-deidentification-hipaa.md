# 07 — HIPAA de-identification (Safe Harbor) as our "no PHI" checklist

Sources:
- https://www.hhs.gov/hipaa/for-professionals/privacy/special-topics/de-identification/index.html (redirects to /hipaa/for-professionals/special-topics/de-identification/index.html; HHS OCR guidance, last reviewed February 3, 2025)
- https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-803/subpart-A/section-803.9 (FDA's own redaction duty, for context)

Retrieved: 2026-12-01

## Context
- OR Insight is not a HIPAA covered entity and holds no PHI by design. We borrow the **Safe Harbor list** from 45 CFR 164.514(b)(2) as an objective, citable checklist for (a) synthetic text and (b) MAUDE narratives after FDA redaction.
- The two HIPAA de-identification methods:
  1. **Expert Determination** (164.514(b)(1)): a qualified expert determines "the risk is very small that the information could be used ... to identify an individual" and "Documents the methods and results".
  2. **Safe Harbor** (164.514(b)(2)): the 18 identifiers below "of the individual or of relatives, employers, or household members of the individual, are removed", AND there is no actual knowledge that the remainder could identify someone.

## The 18 Safe Harbor identifiers (verbatim labels)
(A) Names
(B) All geographic subdivisions smaller than a state, including street address, city, county, precinct, ZIP code, and their equivalent geocodes, except for the initial three digits of the ZIP code if ... the geographic unit formed by combining all ZIP codes with the same three initial digits contains more than 20,000 people (otherwise changed to 000)
(C) All elements of dates (except year) for dates that are directly related to an individual, including birth date, admission date, discharge date, death date, and all ages over 89 and all elements of dates (including year) indicative of such age, except that such ages and elements may be aggregated into a single category of age 90 or older
(D) Telephone numbers
(E) Fax numbers
(F) Email addresses
(G) Social security numbers
(H) Medical record numbers
(I) Health plan beneficiary numbers
(J) Account numbers
(K) Certificate/license numbers
(L) Vehicle identifiers and serial numbers, including license plate numbers
(M) Device identifiers and serial numbers
(N) Web Universal Resource Locators (URLs)
(O) Internet Protocol (IP) addresses
(P) Biometric identifiers, including finger and voice prints
(Q) Full-face photographs and any comparable images
(R) Any other unique identifying number, characteristic, or code, except as permitted by paragraph (c) [re-identification codes]

- "Actual knowledge" (quote): "clear and direct knowledge that the remaining information could be used, either alone or in combination with other information, to identify an individual who is a subject of the information."

## Mapping to automated checks (our design, not HHS text)
| ID | Check on `text_raw` / `text_norm` | Action |
|---|---|---|
| A | spaCy `PERSON` entities; honorific regex `\b(Dr|Mr|Mrs|Ms|Nurse)\.?\s+[A-Z][a-z]+` | quarantine record |
| B | spaCy `GPE`/`LOC`/`FAC` below state level; street regex `\d+\s+\w+\s+(St|Ave|Rd|Blvd)`; ZIP `\b\d{5}(-\d{4})?\b` | quarantine (allow "OR 1–12") |
| C | full dates `\d{1,2}/\d{1,2}/\d{2,4}`, month-name dates; ages `\b(9\d|1[0-1]\d)\s*(yo|y/o|years? old)` | quarantine. Synthetic records carry only a record date (not person-related) |
| D/E | phone regex `\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}` | quarantine |
| F | email regex | quarantine |
| G | `\b\d{3}-\d{2}-\d{4}\b` | quarantine |
| H/I/J/K/R | tokens like `MRN`, `acct`, `member id`, long digit runs `\b\d{7,}\b` | quarantine (MAUDE IDs live in fields, not text) |
| L/M | `serial|S/N|SN[:#]|lot` followed by an alphanumeric run (MAUDE narratives often mention lot numbers) | mask the number |
| N/O | URL and IPv4 regex | mask |
| P/Q | n/a (text only, no images) | — |

## Gotchas
- FDA redaction (803.9, `(b)(6)`) is applied to MAUDE, but FDA deliberately leaves age, sex, weight, race and ethnicity un-redacted (see 05). Ages over 89 can appear. Mask them or quarantine the record.
- Device lot and serial numbers (item M) are common in MAUDE narratives. They aren't about a patient, but Safe Harbor lists them. Masking them is cheap.
- Regexes will produce false positives on catalog and model numbers ("Model 1234567"). Prefer quarantine plus a review report over silently dropping records.
- Synthetic generators can leak PHI-like patterns through templates (e.g. "pt, 92 y/o"). Run the same checks on synthetic output in CI.
- This is a checklist, not a legal determination. Say so in the README.

## Applying this in OR Insight
- Implement `scripts/phi_check.py` with the regex and NER checks above. Run it on every ingested and generated record, and emit `reports/phi_scan.json` (counts per identifier type, record IDs quarantined).
- CI gate: 0 hits allowed in `data/synthetic/feedback.jsonl`. For MAUDE, hits go to `data/quarantine/`, not to the app bundle.
- Synthetic templates: no names, no person-related dates, no ages, no places beyond "OR n". Patient references only as "the patient"/"pt" (docs/03 rule 1).
- Document in README: "We apply the HHS Safe Harbor identifier list as an automated screen; no PHI is collected or published."
