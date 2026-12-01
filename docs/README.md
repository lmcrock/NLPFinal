# OR Insight: Research Docs

**OR Insight** is a Surgical Supply Feedback Analyzer. It analyzes operating-room staff feedback about surgical **instruments, supplies, equipment, manufacturers and workflow efficiency**, using **both NLTK and spaCy** in one app, deployed on **Netlify**.

These docs are the shared context for the team of expert agents that will build the app. Read this page first, then the topic file for your role.

> Research date: 2026-11-30 / 12-01. Each topic file ends with its sources. Facts that come only from community forums, or that could not be checked from the research sandbox, are marked as such inline.

## Index

| # | Topic | File | One-line answer |
|---|---|---|---|
| 1 | What NLTK does best | [01-nltk.md](01-nltk.md) | Tokenizing (with OR-specific normalization), tuned stopwords, **VADER sentiment with an OR lexicon**, FreqDist, collocations |
| 2 | What spaCy does best | [02-spacy.md](02-spacy.md) | **EntityRuler** for INSTRUMENT / SUPPLY / EQUIPMENT / MANUFACTURER, noun chunks, lemmas, and **dependency-based aspect ↔ opinion pairing** |
| 3 | Dataset | [03-dataset.md](03-dataset.md) | **openFDA MAUDE** device-problem narratives (public domain, CC0) + **seeded synthetic staff feedback** with fictional manufacturers; no PHI |
| 4 | Netlify architecture | [04-netlify-architecture.md](04-netlify-architecture.md) | **Python NLP at build time → static JSON**, plus a **Pyodide + NLTK** live box in the browser. No Python Functions on Netlify; no spaCy in Pyodide. |
| 5 | Expert roster | [expert-roster.md](expert-roster.md) | 9 agents (Orchestrator, Meta, NLTK, spaCy, Data, Frontend, Viz, Deploy, QA) with a skills-sharing matrix and build order |
| 6 | Agent brains | [agent-brains.md](agent-brains.md) | Names, personalities, models and knowledge folders of the 9 Claude Code subagents (`.claude/agents/`), wired to 24 skills (`.claude/skills/`). Team guide: [`../CLAUDE.md`](../CLAUDE.md) |

## Key decisions (summary)

1. **How the two libraries split the work.** spaCy finds *what* a comment is about (entities, aspects, structure). NLTK measures *how people feel* and *what recurs* (VADER sentiment, frequencies, collocations). They are joined through **aspect-based sentiment**: spaCy dependency pairs + NLTK VADER scores. See [02 §5](02-spacy.md#5-dependency-parsing--aspect-based-sentiment).
2. **One shared gazetteer** (`or_patterns.jsonl`) drives the spaCy EntityRuler at build time **and** NLTK `MWETokenizer` matching in the browser.
3. **One shared OR sentiment lexicon** (`or_lexicon.json`) extends VADER in both places. Stock VADER mis-scores OR words (e.g. `cut` −1.1, `block` −1.9, `trauma` −1.8) and lacks others (`misfire`, `jammed`, `sharp`).
4. **Data:** real FDA MAUDE malfunction narratives (device fields only; patient data dropped) + 1–2k synthetic staff comments flagged `is_synthetic: true`. Fictional manufacturer names in synthetic data; real names only from real FDA records. Never present MDR counts as failure rates.
5. **Deployment:** Netlify builds with Python (`PYTHON_VERSION = "3.12"`, `requirements.txt`), runs the full pipeline, and publishes `site/`. Netlify Functions are only JS/TS and Go, so no Python runs at request time. Live analysis uses Pyodide (NLTK 3.9.4 is prebuilt; spaCy is not available).
6. **Evaluation:** a 150–200 comment hand-labeled gold set. Compare VADER stock vs. tuned (accuracy, macro-F1) and EntityRuler precision/recall/F1 per label.

## Verified during research

- spaCy 3.8 + `en_core_web_sm` 3.8.0 installed and ran the EntityRuler patterns and the aspect-opinion function from [02](02-spacy.md). Results are recorded in that file.
- VADER lexicon values listed in [01](01-nltk.md) were read from the actual lexicon.
- **Not executed:** live openFDA API calls (the research sandbox blocks `api.fda.gov`). The data agent should run a `limit=1` smoke test first.

## Suggested agent roles (superseded by [expert-roster.md](expert-roster.md))

| Agent | Owns | Primary docs |
|---|---|---|
| Data engineer | `ingest_maude.py`, MAUDE snapshot, cleaning, dedup, unified schema | 03 |
| Synthetic-data author | `make_synthetic.py`, templates, noise, ethics rules, gold-set sampling | 03 |
| NLTK specialist | normalization, stopword policy, VADER + `or_lexicon.json`, FreqDist, collocations, live `live_analyzer.py` | 01, 04 §3 |
| spaCy specialist | gazetteer → `or_patterns.jsonl`, EntityRuler, noun chunks, lemmas, aspect-opinion extraction, displaCy | 02, 03 §2 |
| Front-end / Netlify engineer | `netlify.toml`, build command, static dashboard, Pyodide Web Worker, JSON contract | 04 |
| Evaluator / QA | gold labels, metrics (`eval.json`), pytest edge cases (OR vs "or", negation, ALL CAPS) | 01 §3, 03 §5 |

## Proposed repository layout

See [04 §5](04-netlify-architecture.md#5-proposed-repository-layout).
