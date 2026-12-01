# OR Insight: Expert Roster

> Defines the agent team that builds **OR Insight**, the Surgical Supply Feedback Analyzer, from the research in this folder ([01](01-nltk.md), [02](02-spacy.md), [03](03-dataset.md), [04](04-netlify-architecture.md)).

## Scope: what the team does and doesn't build

The architecture in [04](04-netlify-architecture.md) has three runtime surfaces:

1. **Python build step:** NLTK + spaCy run once on Netlify's build image and write static JSON.
2. **Static site:** HTML/CSS/JS dashboard served from Netlify's CDN.
3. **Pyodide:** NLTK runs live in the browser (Web Worker) using the shared lexicon and gazetteer.

**Out of scope, so no roles for them:** backend/API developers (Netlify can't run Python Functions), database administrators (no database; data is static JSON), ML training engineers (rules + VADER; custom NER training is a stretch goal owned by the spaCy expert), and cloud/DevOps beyond Netlify.

## The team (9 agents)

| # | Agent | One-line job description |
|---|---|---|
| 1 | **Orchestrator** | Breaks the project into tasks, assigns them, sequences handoffs, owns the shared contracts, and merges work into one working build. |
| 2 | **Meta agent** | Designs and tunes the other agents' prompts and boundaries, watches how the team is working, and fixes the process (not the product) when it drifts. |
| 3 | **NLTK expert** | Owns tokenization, normalization, stopword policy, VADER + OR lexicon, FreqDist and collocations, both at build time and in the Pyodide live analyzer. |
| 4 | **spaCy expert** | Owns the EntityRuler gazetteer, entities, noun chunks, lemmas, dependency-based aspect↔opinion pairing, and pre-rendered displaCy HTML. |
| 5 | **Data engineer** | Produces the clean, PHI-free dataset: MAUDE snapshot, seeded synthetic staff feedback, unified schema, and the gold-set sample. |
| 6 | **Frontend engineer** | Builds the static site shell and the Pyodide Web Worker that runs the live "analyze a comment" box. |
| 7 | **Visualization specialist** | Turns the pipeline JSON into clear, honest charts and tables (sentiment by item/manufacturer, issues, collocations). |
| 8 | **Deployment engineer** | Makes the Netlify build reproducible and fast: `netlify.toml`, Python and package pins, model and NLTK-data download, publish dir, caching. |
| 9 | **QA / evaluation engineer** | Writes the tests, runs the gold-set evaluation, and verifies the deployed site works end to end. |

---

## Role details

### 1. Orchestrator
**Job:** Break the project into tasks, assign them, sequence handoffs, own the shared contracts, and merge work into one working build.
- **Owns:** the task plan, the [JSON contract](04-netlify-architecture.md#6-static-json-contract-front-end--pipeline), the repo layout ([04 §5](04-netlify-architecture.md#5-proposed-repository-layout)), merge order, and the definition of done.
- **Decides:** which agent owns each file; resolves interface conflicts (e.g. a field rename in `entities.json`).
- **Hands off to:** everyone. Receives process feedback from the Meta agent.

### 2. Meta agent
**Job:** Design and tune the other agents' prompts and boundaries, watch how the team is working, and fix the process (not the product) when it drifts.
- **Owns:** each agent's system prompt / instructions, this roster, and the [docs index](README.md).
- **Watches for:** two agents editing the same file, NLTK/spaCy logic duplicated or diverging, scope creep toward backends Netlify can't run, ethics-rule drift (real brands in synthetic complaints, PHI).
- **Does not:** write product code or make product decisions. It recommends changes to the Orchestrator.

### 3. NLTK expert
**Job:** Own tokenization, normalization, stopword policy, VADER + OR lexicon, FreqDist and collocations, both at build time and in the Pyodide live analyzer.
- **Owns:** `pipeline/nltk_stage.py`, `data/lexicon/or_lexicon.json`, the shared `normalize()` function, `site/py/live_analyzer.py` (Python logic only).
- **Key rules from research:** handle "OR" before lowercasing; keep negations; never remove stopwords before VADER; neutralize `cut`, `block`, `trauma`, `tumor`; pin `nltk==3.9.4` to match Pyodide.

### 4. spaCy expert
**Job:** Own the EntityRuler gazetteer, entities, noun chunks, lemmas, dependency-based aspect↔opinion pairing, and pre-rendered displaCy HTML.
- **Owns:** `pipeline/spacy_stage.py`, `pipeline/build_patterns.py`, `data/patterns/or_patterns.jsonl`, and the exported `or_gazetteer.json` (consumed by the NLTK live analyzer).
- **Key rules from research:** ruler `before="ner"`; `LOWER` + `IN` lists for plural-only nouns ("scissors"); sentence-case ALL CAPS MAUDE text; post-filter aspect pairs (no opinions inside entity spans; follow `xcomp` after light verbs).

### 5. Data engineer
**Job:** Produce the clean, PHI-free dataset: MAUDE snapshot, seeded synthetic staff feedback, unified schema, and the gold-set sample.
- **Owns:** `pipeline/ingest_maude.py`, `pipeline/make_synthetic.py`, `data/raw/`, `data/synthetic/`, the unified record schema ([03 §4](03-dataset.md#4-unified-processed-schema)), and the gold-set sample file.
- **Key rules from research:** keep only Malfunction reports and device fields (drop the `patient` array); strip `(b)(4)`/`(b)(6)` redactions; deduplicate; commit a dated snapshot (no openFDA calls during Netlify builds); fictional manufacturers only in synthetic data; `is_synthetic: true` on every synthetic record.

### 6. Frontend engineer
**Job:** Build the static site shell and the Pyodide Web Worker that runs the live "analyze a comment" box.
- **Owns:** `site/index.html`, `site/app.js`, `site/styles.css`, `site/worker.js`, page layout, source filter (MAUDE / synthetic), the synthetic badge, and the About/disclaimer page.
- **Key rules from research:** pinned Pyodide version from jsDelivr; Pyodide runs in a Web Worker; NLTK data loaded from the same origin (`nltk_data.zip`, `unpackArchive` to `/`); clear loading state; no framework or backend needed.

### 7. Visualization specialist
**Job:** Turn the pipeline JSON into clear, honest charts and tables (sentiment by item/manufacturer, issues, collocations).
- **Owns:** chart modules, chart colours and legends, embedding of displaCy HTML, and the evaluation-results panel.
- **Key rules from research:** say "share of reports", never "failure rate", for MAUDE; show source splits (real vs. synthetic); diverging scale for VADER compound centred at 0; readable on a phone.

### 8. Deployment engineer
**Job:** Make the Netlify build reproducible and fast: `netlify.toml`, Python and package pins, model and NLTK-data download, publish dir, caching.
- **Owns:** `netlify.toml`, `requirements.txt` (pins), build command, `.gitignore` for generated files, cache headers, Deploy Preview checks.
- **Key rules from research:** `PYTHON_VERSION = "3.12"`; pinned `en_core_web_sm` wheel if `spacy download` is flaky; `python -m zipfile` fallback for zipping NLTK data; keep the build well under the 15-minute default; no Python in Netlify Functions.

### 9. QA / evaluation engineer
**Job:** Write the tests, run the gold-set evaluation, and verify the deployed site works end to end.
- **Owns:** `tests/` (pytest), `data/gold/gold_labels.jsonl` labeling protocol and κ agreement, `site/data/eval.json`, and the post-deploy smoke check (Playwright against the Deploy Preview).
- **Must-have test cases:** "OR 4" vs. "or"; negation ("did not fire"); ALL CAPS MAUDE text; "scissors" lemma; mixed-sentiment "…but…" comments; **live (Pyodide) and build outputs agree** on the same input; no PHI-like patterns in the dataset.

---

## Skills matrix: who shares each skill

● = primary owner of the skill · ○ = needs working knowledge of it

| Skill | Orch | Meta | NLTK | spaCy | Data | Front | Viz | Deploy | QA |
|---|---|---|---|---|---|---|---|---|---|
| **Python 3.12 (pipeline code)** | ○ | | ● | ● | ● | | | ○ | ● |
| **NLTK** (tokenize, stopwords, `MWETokenizer`, `edit_distance`) | | | ● | ○ | ○ | | | | ○ |
| **VADER sentiment + lexicon tuning** | | | ● | ○ | | | | | ○ |
| **FreqDist / collocations (PMI, likelihood ratio)** | | | ● | | | | ○ | | |
| **spaCy pipelines + EntityRuler / Matcher / PhraseMatcher** | | | ○ | ● | ○ | | | | ○ |
| **Dependency parsing / aspect-based sentiment** | | | ○ | ● | | | | | ○ |
| **displaCy rendering** | | | | ● | | ○ | ○ | | |
| **Shared text normalization** (OR, redactions, abbreviations, casing) | | | ● | ● | ● | | | | ○ |
| **Surgical domain vocabulary** (instruments, supplies, equipment, OR workflow) | | | ○ | ● | ● | | ○ | | ○ |
| **openFDA / MAUDE data handling** | | | | ○ | ● | | ○ | | |
| **Synthetic data generation (seeded templates)** | | | | | ● | | | | ○ |
| **Data ethics & privacy** (no PHI, fictional makers, MDR caveats) | ○ | ● | | | ● | | ● | | ● |
| **JSON contract / schema design** | ● | | ○ | ○ | ○ | ○ | ○ | | ○ |
| **Pyodide (Web Worker, packages, virtual FS)** | | | ● | | | ● | | ○ | ○ |
| **HTML / CSS / vanilla JS** | | | | | | ● | ● | | ○ |
| **Charting & data visualization** | | | | | | ○ | ● | | |
| **Accessibility & responsive layout** | | | | | | ● | ● | | ○ |
| **Netlify build & config** (`netlify.toml`, env vars, publish dir) | ○ | | | | | ○ | | ● | ○ |
| **Dependency & version pinning** (nltk 3.9.4, spaCy 3.8, model, Pyodide) | ○ | | ○ | ○ | | ○ | | ● | |
| **Testing** (pytest, Playwright) | | | ○ | ○ | | ○ | | ○ | ● |
| **Evaluation metrics** (accuracy, macro-F1, P/R/F1, Cohen's κ) | | | ○ | ○ | ○ | | ○ | | ● |
| **Git workflow & code review** | ● | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ○ |
| **Task planning & dependency sequencing** | ● | ○ | | | | | | | |
| **Prompt / agent design & process review** | ○ | ● | | | | | | | |

### Skill-sharing hot spots (where agents must coordinate)

- **NLTK ↔ spaCy:** the shared `normalize()`, the gazetteer (spaCy writes `or_patterns.jsonl` and `or_gazetteer.json`; NLTK reads them), and aspect sentiment (spaCy finds the pair; NLTK's VADER scores it).
- **NLTK ↔ Frontend:** Pyodide. NLTK writes `live_analyzer.py`; Frontend loads it in `worker.js`.
- **Data ↔ spaCy:** surgical vocabulary and FDA device/manufacturer names feed the gazetteer.
- **Viz ↔ Data ↔ QA ↔ Meta:** data-ethics wording (no "failure rates", synthetic badge, no PHI).
- **Deploy ↔ everyone:** version pins must match across `requirements.txt`, Pyodide's NLTK, and the spaCy model.

## Build order (Orchestrator's critical path)

```
Phase 0  Orchestrator + Meta     task plan, agent prompts, JSON contract, repo skeleton
Phase 1  Data · Deploy           dataset + schema ‖ netlify.toml + empty site deploys green
Phase 2  spaCy → NLTK            gazetteer/patterns first, then NLTK uses them (MWE, aspect scoring)
Phase 3  Front · Viz             dashboard on real JSON ‖ Pyodide live box
Phase 4  QA                      tests, gold-set eval → eval.json, Deploy Preview smoke test
Phase 5  Orchestrator + Meta     final merge to main, docs + retro
```

Agents in the same phase work in parallel on separate files. The JSON contract and the shared pattern/lexicon files are the only cross-agent interfaces, and changes to them go through the Orchestrator.
