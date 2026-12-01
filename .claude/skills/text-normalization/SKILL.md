---
name: text-normalization
description: "The single normalize() used by NLTK, spaCy, data ingest and the Pyodide analyzer: OR\u2192operating_room, FDA redaction stripping, abbreviations, casing variants. Use whenever text is cleaned or compared across stages."
metadata:
  primary-owners: ["nltk-expert", "spacy-expert", "data-engineer"]
  working-knowledge: ["qa-engineer"]
---

# Shared text normalization

**Primary owner(s):** nltk-expert, spacy-expert, data-engineer · **Also used by:** qa-engineer

## Rules
- One implementation: `pipeline/textnorm.py` (pure Python, stdlib `re` only) — imported by the pipeline **and** copied verbatim into Pyodide via the build (never re-implemented in JS).
- Order: strip FDA redactions `\(b\)\(\d\)` → collapse whitespace → `\bOR\s?(\d+)\b` → `or_room_\1` → case-sensitive `\bOR\b` → `operating_room` → abbreviation map (`pt`, `SPD`, `lap chole`, `ESU`, `TKA` …) → size tokens (`3-0` → `size_3_0`, `#10 blade`).
- Keep three fields per record: `text_raw` (display), `text_norm` (normalized, original case, for VADER), `text_spacy` (sentence-cased when the raw text is ≥ 60% uppercase, for spaCy).
- Strip MAUDE boilerplate sentences from a maintained list; count what was removed.
- Changes require the QA regression tests ("OR 4" vs "or", redactions, ALL CAPS) to pass.

## References
`docs/01-nltk.md` §1, `docs/02-spacy.md` §6, `docs/03-dataset.md` §1.
