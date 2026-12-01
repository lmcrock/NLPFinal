# OR Insight: Surgical Supply Feedback Analyzer

OR Insight analyzes operating-room staff feedback about surgical **instruments, supplies, equipment, manufacturers and workflow** using **both NLTK and spaCy**. It is deployed as a static site on **Netlify**.

> **Synthetic data.** All 1,400 comments are clearly labeled synthetic demonstration data. They come from seeded templates and name **fictional** manufacturers. There is no patient or private data, and no API keys are needed. No openFDA MAUDE snapshot is committed. The optional offline tool `pipeline/ingest_maude.py` can add one later.

Repository: https://github.com/lmcrock/NLPFinal

## What it does
- **spaCy (build time):**
  - `en_core_web_sm` with an **EntityRuler before `ner`** that tags INSTRUMENT / SUPPLY / EQUIPMENT / MANUFACTURER;
  - an issue **Matcher** (misfire, jam, tear, wet pack, back order, …);
  - noun chunks and lemmas;
  - **dependency-based aspect ↔ opinion pairs** (amod, acomp, verb subject/object, conj, light verb → xcomp, negation), each scored with VADER;
  - pre-rendered **displaCy** HTML.
- **NLTK (build time and live):**
  - OR-aware tokenizing: `OR 4` → `or_room_4`, abbreviations, gazetteer MWEs, and edit-distance spelling correction;
  - a custom stopword list that keeps negations;
  - **VADER + an OR lexicon**, scored per sentence and per comment;
  - **FreqDist / ConditionalFreqDist** keywords;
  - **bigram/trigram collocations** (likelihood ratio and PMI, frequency filtered);
  - keyword-in-context concordances.
- **Dashboard:**
  - filters by source, category, role and service line;
  - 8 interactive Chart.js charts with tooltips, data tables, and click-to-filter on items and issues;
  - a spaCy panel (displaCy, stock NER vs. EntityRuler, tokens, lemmas, dependencies);
  - an evaluation panel;
  - a comment explorer;
  - a **live analyzer**.
  - Works at 320 px, in light and dark mode, and is keyboard accessible.
- **Two clearly separated modes:**
  - *Build-time analysis*: spaCy + NLTK, pre-computed during the Netlify build.
  - *Live in-browser analysis*: NLTK via Pyodide 314.0.8 in a module Web Worker. spaCy does not run in the browser, so live entities come from the gazetteer exported from spaCy's patterns.

## Architecture
```
data/synthetic/feedback.jsonl ─┐
data/patterns/* (spaCy vocab) ─┼─► pipeline/build_site_data.py (Netlify build, Python 3.12)
data/lexicon/or_lexicon.json ──┘      ├─ nltk_stage.py  (uses site/py/live_analyzer.py)
                                      ├─ spacy_stage.py (EntityRuler, Matcher, deps, displaCy)
                                      └─ evaluate.py    (gold set → eval.json)
                                             ▼
                              site/data/*.json  +  site/nltk_data.zip
                                             ▼
            site/index.html + app.js + charts/*.js (static)   site/worker.js → Pyodide + NLTK
```
There are no Python Functions or servers: Netlify Functions run only JS/TS and Go. The details are in [docs/04-netlify-architecture.md](docs/04-netlify-architecture.md). The JSON contract is in [docs/PLAN.md](docs/PLAN.md).

## Build, test, run locally
```bash
pip install -r requirements.txt pytest
bash scripts/build_local.sh        # NLTK data → prune → check → zip → pipeline (≈5 s pipeline)
python3 -m pytest -q               # 53 tests
(cd site && python3 -m http.server 8000)   # open http://localhost:8000
```

`scripts/build_local.sh` reproduces the Netlify build command. It uses a proxy CA bundle only when one exists on the machine.

Playwright smoke test (needs Node and Playwright):
```bash
node tests/e2e/smoke.mjs                      # uses the real jsDelivr CDN
VENDOR_DIR=/path/to/vendor node tests/e2e/smoke.mjs   # sandbox: serve local Chart.js/Pyodide copies
node tests/e2e/smoke.mjs https://<deploy-preview>.netlify.app/
```

## Deploy (Netlify)
- `netlify.toml` sets `publish = "site"` and `PYTHON_VERSION = "3.12"`. The build command downloads the NLTK data, checks it with `nltk.data.find`, zips it with `python -m zipfile -c`, then runs `python pipeline/build_site_data.py`.
- `requirements.txt` pins `nltk==3.9.4` (the version Pyodide ships), `spacy==3.8.18` and the `en_core_web_sm` 3.8.0 wheel URL.
- The build makes **no network calls**. Connect the repo in Netlify; there are no environment variables or keys to set.

## Evaluation (from `site/data/eval.json`)
| Label source | Model | Accuracy | Macro-F1 |
|---|---|---|---|
| Team labels, synthetic, LLM-labeled (n=159) | Stock VADER | 0.553 | 0.557 |
| Team labels, synthetic, LLM-labeled (n=159) | VADER + OR lexicon | **0.761** | **0.733** |
| Template-derived (n=1,400) | Stock VADER | 0.561 | 0.555 |
| Template-derived (n=1,400) | VADER + OR lexicon | **0.742** | **0.715** |

- **EntityRuler on team labels (synthetic, LLM-labeled):** exact-span micro F1 0.974; lenient overlap F1 0.988.
- **Issue Matcher vs. template labels:** F1 0.832.
- **Labeling protocol and caveats** are in [data/README.md](data/README.md). The 159 team labels were made by an LLM agent; a second LLM agent (Vera) blind-labeled 64 of them (κ = 1.000, LLM–LLM agreement on unambiguous templates, not human agreement). A leakage ablation (removing lexicon entries possibly added after viewing labels) moves tuned accuracy 0.761 → 0.748, so the gain over stock VADER (0.553) holds. Round-3 lexicon additions (clog forms, `alarming`, `please` → 0.0) came from manual testing on the deployed site, not from the labels, but they were added after the evaluation existed, so the tuned numbers remain in-sample. All labeled records are synthetic; template labels are not human labels.

## Docs
- [docs/README.md](docs/README.md): research index.
- Topic docs:
  - [01 NLTK](docs/01-nltk.md)
  - [02 spaCy](docs/02-spacy.md)
  - [03 Dataset](docs/03-dataset.md)
  - [04 Netlify](docs/04-netlify-architecture.md)
- [docs/PLAN.md](docs/PLAN.md): task board and JSON contract.
- [docs/BUILD-LOG.md](docs/BUILD-LOG.md): who did what, verification, results, retro.
- Agent team:
  - [CLAUDE.md](CLAUDE.md)
  - [docs/expert-roster.md](docs/expert-roster.md)
  - [docs/agent-brains.md](docs/agent-brains.md)
- The site's [Resources page](site/resources.html) has references and the agent table.

## Ethics
- No PHI.
- Fictional manufacturers only in synthetic data.
- Every synthetic record has `is_synthetic: true`, and a synthetic badge appears throughout the UI.
- Results are reported as shares of comments only. MAUDE reports, if added, are unverified and cannot be used to estimate how often a device malfunctions.
- The build and the tests fail if published text contains PHI-like patterns or banned wording.
