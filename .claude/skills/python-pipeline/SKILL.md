---
name: python-pipeline
description: "Conventions for OR Insight's Python build pipeline (pipeline/*.py) that runs on Netlify at build time. Use when writing or reviewing pipeline code, stage modules, or build_site_data.py."
metadata:
  primary-owners: ["nltk-expert", "spacy-expert", "data-engineer", "qa-engineer"]
  working-knowledge: ["orchestrator", "deploy-engineer"]
---

# Python 3.12 build pipeline

**Primary owner(s):** nltk-expert, spacy-expert, data-engineer, qa-engineer · **Also used by:** orchestrator, deploy-engineer

## Rules
- Target **Python 3.12** (`PYTHON_VERSION = "3.12"` on Netlify). Standard library + `nltk`, `spacy` only, unless the Orchestrator approves a new dependency.
- Layout: `pipeline/ingest_maude.py`, `make_synthetic.py`, `build_patterns.py`, `nltk_stage.py`, `spacy_stage.py`, `build_site_data.py` (orchestrates). One module per owner.
- Pure functions per stage: input = list of unified records (`docs/03-dataset.md` §4), output = plain dicts that are JSON-serializable. No global state besides cached models.
- Load models once: `nlp = spacy.load(...)` and `SentimentIntensityAnalyzer()` at module level or in a cached factory; batch with `nlp.pipe(texts, batch_size=256)`.
- Deterministic output: seeded RNG, sorted keys (`json.dump(..., sort_keys=True, ensure_ascii=False, indent=None)`), stable ordering of lists.
- **No network calls during the Netlify build.** Read the committed snapshot in `data/raw/`.
- Paths via `pathlib.Path(__file__).resolve().parents[1]`; never assume the CWD.
- Log counts per stage to stdout (records in/out, dropped, elapsed seconds) so build logs show progress.
- Type hints + docstrings on public functions; `if __name__ == "__main__":` entry points.

## Done when
`python pipeline/build_site_data.py` runs from a clean checkout in < 5 min and writes every file in the JSON contract (skill `json-contract`).
