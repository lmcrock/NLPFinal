# OR Insight data

All data here is committed so the Netlify build needs **no network access and no API keys**.

| Path | Producer | What it is |
|---|---|---|
| `synthetic/feedback.jsonl` | `pipeline/make_synthetic.py` (data-engineer, Dex) | 1,400 **synthetic** OR staff comments, seeded with `random.Random(42)` (byte-identical on every run). Every record has `"is_synthetic": true`. Manufacturers are **fictional**. No patient, staff or facility data. |
| `raw/` | `pipeline/ingest_maude.py` (optional, offline) | Empty in this build: no openFDA MAUDE snapshot is committed. The site states this. A maintainer with an openFDA API key may add `maude_snapshot_<YYYYMMDD>.jsonl`; the build then merges it automatically. |
| `patterns/or_patterns.jsonl` | `pipeline/build_patterns.py` (spacy-expert, Tessa) | spaCy EntityRuler patterns: INSTRUMENT / SUPPLY / EQUIPMENT / MANUFACTURER. |
| `patterns/or_issue_patterns.json` | same | Issue `Matcher` patterns (LEMMA or LOWER inflected forms). |
| `patterns/or_gazetteer.json` | same | `{normalized phrase: [LABEL, id]}`, the spaCy vocabulary exported for NLTK `MWETokenizer` (build + Pyodide live analyzer). |
| `patterns/or_catalog.json` | same | Display names for item / manufacturer / issue ids. |
| `lexicon/or_lexicon.json` | nltk-expert (Lex) | OR additions/overrides for VADER. Same file is loaded at build time and in the browser. |
| `gold/sample.jsonl` | `make_synthetic.py` | 159-record stratified sample (category x template polarity) drawn for labeling. |
| `gold/gold_labels.jsonl` | team labeling (see below) | Team gold labels: sentiment + entity spans. |

## Synthetic record schema

`id, source ("synthetic"), is_synthetic (true), date, role, service_line, procedure_type, category, item, item_id, manufacturer, rating, template_polarity, gold_sentiment, gold_issue, text_raw, text_norm` (unified schema in `docs/03-dataset.md` §4 plus the template labels).

`gold_sentiment` / `gold_issue` are **template-derived** (the label the template was written to express; `mixed` -> `neutral`). They are not human labels.

## Gold set labeling protocol (`gold/gold_labels.jsonl`)

- **Who:** labeled in this build session by Harper (the orchestrator session, Claude Opus) acting in the data-engineer / QA labeling role, because the specialist subagents could not be spawned in this session (see `docs/BUILD-LOG.md`). One annotation pass; **no second independent annotator**, so no inter-annotator kappa is reported. `eval.json` instead reports kappa between the team labels and the template labels, and says so.
- **How:** each comment was read on its own text only, without looking at the template polarity or any model output.
- **Sentiment:** overall comment sentiment (`positive` / `neutral` / `negative`). Factual or logistics notes are `neutral`. Genuine praise plus a complaint ("…precise, but … kept flickering") is `neutral` (mixed). Faint praise plus a complaint ("…was fine, but … ripped") is `negative`.
- **Entities:** exact surface spans for INSTRUMENT / SUPPLY / EQUIPMENT / MANUFACTURER, following the label scheme in `docs/02-spacy.md` §2 and the project catalog (instrument trays/sets are EQUIPMENT; a bare "generator" on an ESU is EQUIPMENT; misspelled maker names are still MANUFACTURER). Procedures, roles and departments (SPD) are not entities.
- **Sources:** all 159 records are synthetic because no MAUDE snapshot is committed (the docs' 50/50 MAUDE split is not possible in this build).
