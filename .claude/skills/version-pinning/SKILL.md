---
name: version-pinning
description: "Keeping NLTK, spaCy, the en_core_web_sm model, Python, Pyodide and Chart.js versions pinned and consistent across build and browser. Use when adding/upgrading any dependency or CDN script."
metadata:
  primary-owners: ["deploy-engineer"]
  working-knowledge: ["orchestrator", "nltk-expert", "spacy-expert", "frontend-engineer"]
---

# Dependency & version pinning

**Primary owner(s):** deploy-engineer · **Also used by:** orchestrator, nltk-expert, spacy-expert, frontend-engineer

## Pins (single table, kept in `requirements.txt` + `docs/04`)
| Component | Pin | Why |
|---|---|---|
| Python | 3.12 | spaCy 3.8 wheels |
| nltk | ==3.9.4 | must equal Pyodide's NLTK |
| spacy | ==3.8.x (exact after first green build) | model compatibility |
| en_core_web_sm | `en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl` | major.minor must match spaCy |
| Pyodide | 314.0.8 (`…/pyodide/v314.0.8/full/pyodide.mjs`) | reproducible browser runtime; ships nltk 3.9.4 |
| Chart.js | 4.6.2 (`…/npm/chart.js@4.6.2/dist/chart.umd.min.js`) | no surprise breaking changes |

## Rules
- Upgrades are one change at a time with QA parity + regression tests green.
- If Pyodide's NLTK version changes, bump `requirements.txt` to match in the same PR.
- No unpinned `latest` URLs anywhere.
