---
name: pyodide-runtime
description: "Running OR Insight's NLTK analyzer in the browser with Pyodide in a Web Worker: pinned CDN version, loadPackage('nltk'), NLTK data zip unpacked to the virtual FS, shared lexicon/gazetteer. Use when editing worker.js or live_analyzer.py."
metadata:
  primary-owners: ["nltk-expert", "frontend-engineer"]
  working-knowledge: ["deploy-engineer", "qa-engineer"]
---

# Pyodide live analyzer

**Primary owner(s):** nltk-expert, frontend-engineer · **Also used by:** deploy-engineer, qa-engineer

## Rules
- Load Pyodide from jsDelivr with an **exact pinned version**: `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` (stable on 2026-12-01); never "latest".
- Run in a **module Web Worker** (`new Worker("/worker.js", {type: "module"})` + `import { loadPyodide } from "…/pyodide.mjs"`). Classic workers with `importScripts()` are not supported by current Pyodide; main thread shows "Loading Python NLP engine…" then results (aria-live).
- `await pyodide.loadPackage("nltk")` (Pyodide ships NLTK 3.9.4). **spaCy is not available in Pyodide** — live mode uses NLTK + the spaCy-exported gazetteer.
- NLTK data: build writes `site/nltk_data.zip` (top folder `nltk_data/`); worker fetches it from the same origin and calls `pyodide.unpackArchive(buf, "zip", {extractDir: "/"})`; Python adds `/nltk_data` to `nltk.data.path`. Never call `nltk.download()` in the browser.
- Worker fetches `or_lexicon.json`, `or_gazetteer.json`, `py/textnorm.py`, `py/live_analyzer.py`; Python `analyze(text) -> json str` returns `{sentences, compound, label, entities, issues}`.
- Live and build results for the same text must match (QA parity test).

## References
`docs/04-netlify-architecture.md` §3, `knowledge/frontend-engineer/01-04*.md`.
