---
name: testing-pytest-playwright
description: "Writing OR Insight tests: pytest unit/regression tests for normalization, NLTK and spaCy stages, JSON schema checks, and a Playwright smoke test of the deployed Netlify site. Use when adding or running tests."
metadata:
  primary-owners: ["qa-engineer"]
  working-knowledge: ["nltk-expert", "spacy-expert", "frontend-engineer", "deploy-engineer"]
---

# Testing with pytest & Playwright

**Primary owner(s):** qa-engineer · **Also used by:** nltk-expert, spacy-expert, frontend-engineer, deploy-engineer

## Rules
- `tests/` with pytest; session-scoped fixture loads the spaCy pipeline (ruler included) once.
- Must-have cases: "OR 4" vs "or"; negation ("did not fire"); ALL CAPS MAUDE text; "scissors" lemma; mixed "…but…" comments; FDA redaction stripping; every gazetteer pattern (positive + near-miss); verified aspect pairs from `docs/02-spacy.md` §5.
- Schema tests for every file in the JSON contract.
- Ethics scan test (skill `data-ethics-privacy`).
- Parity test: Python `live_analyzer.analyze()` output equals the build output for 20 fixed comments.
- Playwright (Deploy Preview URL): page loads, charts render, filter works, live analyzer returns a result within 60 s, no console errors.
- Tests are fast (< 60 s excluding Playwright) and deterministic.

## References
`knowledge/qa-engineer/01-02*.md`.
