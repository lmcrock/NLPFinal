"""Generate .claude/skills/<name>/SKILL.md for the OR Insight team.

Single source of truth for the 24 skills and which agents use them
(primary owner = "●", working knowledge = "○"), mirroring docs/expert-roster.md.
"""
import json, os, sys, textwrap

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AGENTS = ["orchestrator", "meta-agent", "nltk-expert", "spacy-expert", "data-engineer",
          "frontend-engineer", "viz-specialist", "deploy-engineer", "qa-engineer"]

# name: (title, description, owners(primary), users(working), body)
S = {}

def skill(name, title, desc, primary, working, body):
    S[name] = dict(title=title, desc=desc, primary=primary, working=working, body=textwrap.dedent(body).strip())

skill("python-pipeline", "Python 3.12 build pipeline",
  "Conventions for OR Insight's Python build pipeline (pipeline/*.py) that runs on Netlify at build time. Use when writing or reviewing pipeline code, stage modules, or build_site_data.py.",
  ["nltk-expert", "spacy-expert", "data-engineer", "qa-engineer"], ["orchestrator", "deploy-engineer"], """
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
  """)

skill("nltk-text-processing", "NLTK tokenization & stopwords",
  "How OR Insight tokenizes and filters text with NLTK: word/sent tokenizers, punkt_tab, MWETokenizer with the shared gazetteer, edit_distance, and the custom stopword policy. Use when touching tokenization or stopword code (build or Pyodide).",
  ["nltk-expert"], ["spacy-expert", "data-engineer", "qa-engineer"], """
  ## Rules
  - NLTK **3.9.4** everywhere (matches Pyodide). Data packages: `punkt_tab`, `stopwords`, `vader_lexicon` (not `punkt`).
  - Pipeline: `normalize()` (skill `text-normalization`) → `word_tokenize` → lowercase → abbreviation map → `MWETokenizer` built from `or_gazetteer.json` (separator `_`).
  - Sentences: `sent_tokenize` for per-sentence VADER.
  - Stopwords = `stopwords.words("english")` **minus** negations/intensifiers (`not, no, nor, never, n't` and the full n't forms, `very, too, again, off, out, down`); note `word_tokenize` makes "didn't" → `did` + `n't` **plus** domain stopwords (`case, patient, procedure, surgery, room, today, used, use, ...`) tuned from FreqDist.
  - Never remove stopwords before VADER.
  - Fuzzy match misspelled items with `nltk.edit_distance` (≤ 2 for tokens ≥ 6 chars) against gazetteer keys.
  - The same functions must run unchanged in Pyodide (`site/py/live_analyzer.py`): no file-system assumptions beyond `nltk.data.path`.

  ## References
  `docs/01-nltk.md` §1–2, `knowledge/nltk-expert/01-tokenizers.md`, `02-stopwords.md`, `06-data-downloads.md`.
  """)

skill("vader-sentiment", "VADER sentiment with the OR lexicon",
  "Scoring OR staff feedback with NLTK VADER plus OR Insight's domain lexicon (data/lexicon/or_lexicon.json). Use when computing, tuning, or evaluating sentiment scores.",
  ["nltk-expert"], ["spacy-expert", "qa-engineer"], """
  ## Rules
  - `SentimentIntensityAnalyzer()` then `sia.lexicon.update(json.load(or_lexicon.json))`. The JSON file is the **only** place lexicon changes live; build and Pyodide load the same file.
  - Labels from `compound`: ≥ 0.05 positive, ≤ -0.05 negative, else neutral.
  - Score raw-cased sentences (VADER uses CAPS emphasis and "!"); split with `sent_tokenize`; keep per-sentence scores.
  - Neutralize OR-neutral words present in stock VADER: `cut` (-1.1), `block` (-1.9), `trauma` (-1.8), `tumor` (-1.6) → 0.0.
  - Add missing domain words, e.g. `misfire/misfired` -2.5, `jammed` -2.0, `backordered` -1.5, `bioburden` -2.5, `sharp` +1.5, `ergonomic` +2.0, `reliable` +2.0.
  - Aspect scoring: score the opinion phrase (opinion token + `neg`/`advmod` children) found by the spaCy expert (skill `aspect-sentiment-parsing`).
  - Every lexicon change needs a before/after number on the gold set (skill `evaluation-metrics`).

  ## References
  `docs/01-nltk.md` §3, `knowledge/nltk-expert/03-vader.md`.
  """)

skill("freqdist-collocations", "FreqDist & collocations",
  "Counting terms and finding recurring problem phrases with NLTK FreqDist, ConditionalFreqDist and Bigram/Trigram collocation finders. Use when producing terms.json / collocations.json or designing those charts.",
  ["nltk-expert"], ["viz-specialist"], """
  ## Rules
  - Inputs: tokens after `nltk-text-processing` stopword filtering, alphabetic only (keep `_` joined MWEs).
  - `FreqDist`: top 25 overall and top 25 in **negative** comments; `ConditionalFreqDist` keyed by `category`, `role`, `manufacturer`, `source`.
  - Collocations on negative comments: `BigramCollocationFinder.from_words`, `apply_freq_filter(3)`, `apply_word_filter(stop or non-alpha)`; rank with `likelihood_ratio` (default) and also report `pmi`. Trigrams likewise.
  - Always report raw counts next to scores; never show PMI without the frequency filter.
  - Output shape (terms.json / collocations.json): `[{"ngram": ["staple","misfire"], "count": 12, "score": 41.3, "measure": "likelihood_ratio", "source": "all|maude|synthetic"}]`.
  - New frequent collocations naming items are proposed to the spaCy expert as gazetteer patterns.

  ## References
  `docs/01-nltk.md` §4–5, `knowledge/nltk-expert/04-freqdist.md`, `05-collocations.md`.
  """)

skill("spacy-entity-ruler", "spaCy pipeline, EntityRuler & matchers",
  "Building OR Insight's spaCy pipeline: en_core_web_sm plus an EntityRuler (before ner) with INSTRUMENT/SUPPLY/EQUIPMENT/MANUFACTURER patterns, Matcher/PhraseMatcher for issues. Use when editing or_patterns.jsonl, spacy_stage.py or build_patterns.py.",
  ["spacy-expert"], ["nltk-expert", "data-engineer", "qa-engineer"], """
  ## Rules
  - `nlp = spacy.load("en_core_web_sm")`; `ruler = nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True})`; `ruler.from_disk("data/patterns/or_patterns.jsonl")`.
  - Why `before="ner"`: the stock model tags "a Kelly clamp" as Kelly = PERSON; a ruler after `ner` without `overwrite_ents` can't fix it (verified).
  - Issue words: match `LEMMA` **or** `LOWER` inflected forms ("jammed" tagged ADJ keeps lemma `jammed`).
  - Labels: `INSTRUMENT`, `SUPPLY`, `EQUIPMENT`, `MANUFACTURER` (+ optional `ISSUE` via `Matcher`). Every pattern has an `id` = canonical item id (read via `ent.ent_id_`).
  - Token patterns on `LOWER`/`LEMMA`; plural-only nouns ("scissors" lemmatizes to "scissor") use `{"LOWER": {"IN": [...]}}`.
  - Large FDA-derived name lists → `PhraseMatcher(nlp.vocab, attr="LOWER")`; resolve overlaps with `spacy.util.filter_spans`.
  - Synthetic manufacturers are fictional; real names come only from FDA records (skill `data-ethics-privacy`).
  - `build_patterns.py` also exports `or_gazetteer.json` = `{"phrase lowercased": ["LABEL", "id"]}` for NLTK/Pyodide.
  - Each new pattern gets a pytest case (positive + near-miss negative).

  ## References
  `docs/02-spacy.md` §1–2, `knowledge/spacy-expert/01-pipelines.md`, `05-entity-ruler.md`, `06-matchers.md`.
  """)

skill("aspect-sentiment-parsing", "Dependency-based aspect sentiment",
  "Linking opinions to the instrument/supply/equipment they describe using spaCy dependency parses, then scoring them with VADER. Use when writing or debugging aspect↔opinion extraction or entity-level sentiment.",
  ["spacy-expert"], ["nltk-expert", "qa-engineer"], """
  ## Rules
  - Extract `(aspect, opinion, negated)` from: `amod` (dull → scissors), `acomp` + `nsubj` (clamp was loose), verb + `nsubj`/`dobj` (stapler misfired / love drapes), `conj` of `amod` (cheap and flimsy gowns). `neg` child ⇒ negated.
  - Post-filters: opinion POS ∈ {ADJ, VERB}; opinion not inside an entity span; skip light verbs (get, keep, have, make, use, do) and follow `xcomp`; drop pronoun aspects.
  - Expand aspect token to its entity span (preferred) or noun chunk; map to canonical `ent_id_`.
  - Score = VADER `compound` of the opinion phrase (opinion + `neg`/`advmod` children), lexicon from skill `vader-sentiment`.
  - Fallback when no pair: assign the sentence compound to every entity in the sentence; mark `"method": "sentence_fallback"`.
  - Output per comment: `aspects: [{"entity_id","label","aspect_text","opinion","negated","score","method"}]`.
  - Verified cases (spaCy 3.8 + sm 3.8.0) in `docs/02-spacy.md` §5 must stay green as regression tests.

  ## References
  `docs/02-spacy.md` §5, `knowledge/spacy-expert/04-noun-chunks-lemmas-deps.md`.
  """)

skill("displacy-rendering", "displaCy static rendering",
  "Pre-rendering spaCy displaCy entity/dependency visuals to static HTML at build time and embedding them in the Netlify site. Use when generating data/displacy/*.html or showing them in the UI.",
  ["spacy-expert"], ["frontend-engineer", "viz-specialist"], """
  ## Rules
  - Render at build time only: `displacy.render(doc, style="ent", page=False, options={"ents": [...], "colors": {...}})` → write `site/data/displacy/<id>.html`. `style="dep"` with `options={"compact": True}` for short sentences only.
  - Colors for custom labels are defined once (shared with the Viz palette, skill `data-visualization`).
  - Dep SVGs get a random id per render, so builds are not byte-identical; `ent` output is deterministic. Prefer `ent` for snapshots/tests.
  - Pick 6–10 showcase comments (mix of sources, entity types, negation) deterministically by id.
  - Frontend inserts the HTML from our own origin into a container (no third-party HTML); wrap in a scrollable box for phone width.
  - Never claim spaCy runs live in the browser; label these panels "pre-computed with spaCy at build time".

  ## References
  `docs/02-spacy.md` §6, `knowledge/spacy-expert/07-displacy.md`, `knowledge/viz-specialist/06-displacy-embedding.md`.
  """)

skill("text-normalization", "Shared text normalization",
  "The single normalize() used by NLTK, spaCy, data ingest and the Pyodide analyzer: OR→operating_room, FDA redaction stripping, abbreviations, casing variants. Use whenever text is cleaned or compared across stages.",
  ["nltk-expert", "spacy-expert", "data-engineer"], ["qa-engineer"], """
  ## Rules
  - One implementation: `pipeline/textnorm.py` (pure Python, stdlib `re` only) — imported by the pipeline **and** copied verbatim into Pyodide via the build (never re-implemented in JS).
  - Order: strip FDA redactions `\\(b\\)\\(\\d\\)` → collapse whitespace → `\\bOR\\s?(\\d+)\\b` → `or_room_\\1` → case-sensitive `\\bOR\\b` → `operating_room` → abbreviation map (`pt`, `SPD`, `lap chole`, `ESU`, `TKA` …) → size tokens (`3-0` → `size_3_0`, `#10 blade`).
  - Keep three fields per record: `text_raw` (display), `text_norm` (normalized, original case, for VADER), `text_spacy` (sentence-cased when the raw text is ≥ 60% uppercase, for spaCy).
  - Strip MAUDE boilerplate sentences from a maintained list; count what was removed.
  - Changes require the QA regression tests ("OR 4" vs "or", redactions, ALL CAPS) to pass.

  ## References
  `docs/01-nltk.md` §1, `docs/02-spacy.md` §6, `docs/03-dataset.md` §1.
  """)

skill("surgical-domain-vocabulary", "Surgical domain vocabulary",
  "OR terminology for instruments, supplies, equipment, roles, service lines and failure modes used to build the gazetteer, synthetic data and dashboard labels. Use when naming, categorizing or recognizing surgical items.",
  ["spacy-expert", "data-engineer"], ["nltk-expert", "viz-specialist", "qa-engineer"], """
  ## Categories
  - **INSTRUMENT** (reusable/handheld): Kelly clamp, hemostat, Mayo / Metzenbaum scissors, Allis, Babcock, DeBakey / Adson forceps, needle driver, scalpel / #10 blade, Richardson / Deaver / Weitlaner / Balfour retractor, trocar, laparoscopic grasper, linear / circular / skin stapler, Bovie (electrosurgical) pencil, Yankauer suction.
  - **SUPPLY** (disposable): suture, staple cartridge / reload, lap sponge, Raytec, drape, gown, gloves, Foley, grounding pad, mesh, specimen bag, bone wax, hemostatic agent.
  - **EQUIPMENT** (capital): OR table, C-arm, insufflator, ESU generator, light source, camera tower, monitor, robot, tourniquet, suction canister, warming blanket, sterilizer, microscope, headlight.
  - **Roles**: circulating RN, scrub tech, surgeon, resident, anesthesia, sterile processing tech, materials manager, OR charge nurse.
  - **Service lines**: general, ortho, cardiac, neuro, OB/GYN, urology, ENT, plastics, vascular.
  - **Issues**: misfire, jam, dull, fray, tear, leak, wet pack, missing instrument, incomplete tray, back order, expired, bioburden, delay, turnover.

  ## Rules
  - Eponymous generic names (Kelly, Metzenbaum) are fine; trademarked brands (Vicryl, LigaSure, Harmonic, Bair Hugger) only from real FDA text, never in synthetic complaints.
  - Canonical ids are snake_case (`metzenbaum_scissors`) and shared by gazetteer, synthetic data and charts.

  ## References
  `docs/02-spacy.md` §2, `docs/03-dataset.md` §3.
  """)

skill("openfda-maude-data", "openFDA MAUDE data handling",
  "Pulling, filtering and cleaning FDA MAUDE device-problem reports via the openFDA device/event API and bulk downloads. Use when writing ingest_maude.py, querying openFDA, or interpreting MAUDE fields.",
  ["data-engineer"], ["spacy-expert", "viz-specialist"], """
  ## Rules
  - Endpoint `https://api.fda.gov/device/event.json`; `limit` ≤ 1000, `skip` ≤ 25000 (use `search_after` via the `Link` header beyond that). openFDA now states an API key is required: use one (`api_key=`; 120,000/day). Large pulls → bulk downloads.
  - Dates in the documented form `date_received:[2024-01-01+TO+2025-12-31]`; `product_problems` has no `.exact`.
  - MAUDE keeps age/sex/weight/race/ethnicity unredacted, so the PHI scan is mandatory. Never keep 510(k) `contact`; never use GMDN terms.
  - Smoke test first: `?limit=1`. Filter `event_type:"Malfunction"`, surgical device keywords, a date range.
  - Keep only: report id, `date_received`, `device[].generic_name/brand_name/manufacturer_d_name/device_report_product_code/openfda.*`, `product_problems`, and `mdr_text[]` where `text_type_code` = "Description of Event or Problem". **Drop the `patient` array and everything else.**
  - Strip `(b)(4)`/`(b)(6)`, dedupe on normalized-text hash, record counts at each step.
  - Ingest runs **offline from the Netlify build** (maintainer machine), writing a dated `data/raw/maude_snapshot_<YYYYMMDD>.jsonl` that is committed.
  - Data is CC0; MDRs are unverified and **cannot** support failure rates or device comparisons.

  ## References
  `docs/03-dataset.md` §1–2, `knowledge/data-engineer/`.
  """)

skill("synthetic-data-generation", "Seeded synthetic feedback",
  "Generating realistic, reproducible synthetic OR staff feedback with templates, slot filling and controlled noise. Use when writing make_synthetic.py, templates, or sampling the gold set.",
  ["data-engineer"], ["qa-engineer"], """
  ## Rules
  - `random.Random(42)`; same seed ⇒ byte-identical `data/synthetic/feedback.jsonl`.
  - Schema per `docs/03-dataset.md` §3 incl. `is_synthetic: true`, `gold_sentiment`, `gold_issue`, `item_id` (canonical id).
  - Templates: negative / positive / mixed ("…but…") / workflow; slots from skill `surgical-domain-vocabulary`; manufacturers fictional only.
  - Noise (probabilistic): abbreviations, negation, CAPS/"!!!", 1–3% typos, length 3 words → 3 sentences, ~10% no gazetteer item.
  - Balance ≈ 50% neg / 25% pos / 25% neutral-mixed; rating 1–5 correlated with intended polarity plus noise.
  - Volume 1,000–2,000. Gold set: 150–200 stratified (½ MAUDE, ½ synthetic) written to `data/gold/sample.jsonl` for labeling.
  - Run the PHI scan (skill `data-ethics-privacy`) on output; fail the script if it hits.

  ## References
  `docs/03-dataset.md` §3, §5.
  """)

skill("data-ethics-privacy", "Data ethics & privacy",
  "Non-negotiable ethics rules for OR Insight: no PHI, fictional manufacturers in synthetic data, honest MAUDE wording, synthetic labeling. Use when creating data, text, charts, or reviewing any output for privacy or misleading claims.",
  ["meta-agent", "data-engineer", "viz-specialist", "qa-engineer"], ["orchestrator"], """
  ## Rules (block the merge if violated)
  1. **No PHI**: no patient names, MRNs, DOBs, ages tied to cases, addresses, phone/email, record numbers, or the other HIPAA Safe Harbor identifiers. Drop MAUDE `patient` data at ingest.
  2. **No real people or facilities**: no staff or hospital names; rooms are "OR 1"–"OR 12".
  3. **Synthetic complaints use fictional manufacturers only.** Real manufacturer and brand names appear only where they came from real FDA records.
  4. Every synthetic record has `is_synthetic: true`; the UI shows a "synthetic" badge and a source filter.
  5. MAUDE wording: "share of reports", "reports mentioning" — **never** "failure rate", "defect rate", "safer/worse device".
  6. About page disclaimer: synthetic data is for demonstration only; MAUDE reports are unverified and cannot establish rates.

  ## Automated checks (QA)
  Regex scan over all published JSON/text for emails, phone numbers, SSN-like and MRN-like digit runs, dates of birth patterns, and the words "failure rate".

  ## References
  `docs/03-dataset.md` "Ethics and safety rules", `knowledge/data-engineer/07-deidentification-hipaa.md`.
  """)

skill("json-contract", "Pipeline ↔ site JSON contract",
  "The static JSON files the Python build writes into site/data/ and the front-end reads, with field names and ownership. Use when producing or consuming any site/data/*.json file or changing its shape.",
  ["orchestrator"], ["nltk-expert", "spacy-expert", "data-engineer", "frontend-engineer", "viz-specialist", "qa-engineer"], """
  ## Files (all under `site/data/`, UTF-8, generated, git-ignored)
  | File | Producer | Shape (top level) |
  |---|---|---|
  | `summary.json` | build_site_data | `{generated_at, counts:{by_source,by_category,by_role,by_service_line}, sentiment:{pos,neu,neg}}` |
  | `entities.json` | spaCy + NLTK | `[{id,label,name,mentions,mean_compound,pos,neu,neg,top_issues,top_manufacturers,by_source}]` |
  | `manufacturers.json` | spaCy + NLTK | `[{name,is_fictional,mentions,mean_compound,top_items,top_issues,by_source}]` |
  | `terms.json`, `collocations.json` | NLTK | see skill `freqdist-collocations` |
  | `comments.json` | all | `[{id,source,is_synthetic,text,sentences:[{text,compound}],entities:[{start,end,label,id}],aspects:[...]}]` |
  | `displacy/<id>.html` | spaCy | static HTML fragments |
  | `eval.json` | QA | `{vader_stock,vader_tuned,ruler:{per_label:{P,R,F1}},kappa}` |
  | `or_lexicon.json`, `or_gazetteer.json` | NLTK / spaCy | shared with Pyodide |

  ## Rules
  - The Orchestrator owns this table; any change = one PR that updates producer, consumer, this skill and a QA schema test together.
  - snake_case keys, ISO dates, numbers rounded to 3 decimals, always include `n`/counts beside averages.
  """)

skill("pyodide-runtime", "Pyodide live analyzer",
  "Running OR Insight's NLTK analyzer in the browser with Pyodide in a Web Worker: pinned CDN version, loadPackage('nltk'), NLTK data zip unpacked to the virtual FS, shared lexicon/gazetteer. Use when editing worker.js or live_analyzer.py.",
  ["nltk-expert", "frontend-engineer"], ["deploy-engineer", "qa-engineer"], """
  ## Rules
  - Load Pyodide from jsDelivr with an **exact pinned version**: `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` (stable on 2026-12-01); never "latest".
  - Run in a **module Web Worker** (`new Worker("/worker.js", {type: "module"})` + `import { loadPyodide } from "…/pyodide.mjs"`). Classic workers with `importScripts()` are not supported by current Pyodide; main thread shows "Loading Python NLP engine…" then results (aria-live).
  - `await pyodide.loadPackage("nltk")` (Pyodide ships NLTK 3.9.4). **spaCy is not available in Pyodide** — live mode uses NLTK + the spaCy-exported gazetteer.
  - NLTK data: build writes `site/nltk_data.zip` (top folder `nltk_data/`); worker fetches it from the same origin and calls `pyodide.unpackArchive(buf, "zip", {extractDir: "/"})`; Python adds `/nltk_data` to `nltk.data.path`. Never call `nltk.download()` in the browser.
  - Worker fetches `or_lexicon.json`, `or_gazetteer.json`, `py/textnorm.py`, `py/live_analyzer.py`; Python `analyze(text) -> json str` returns `{sentences, compound, label, entities, issues}`.
  - Live and build results for the same text must match (QA parity test).

  ## References
  `docs/04-netlify-architecture.md` §3, `knowledge/frontend-engineer/01-04*.md`.
  """)

skill("static-web-frontend", "Static HTML/CSS/vanilla JS",
  "Building the OR Insight static site with plain HTML, CSS and vanilla JS (no framework, no backend). Use when creating pages, layout, filters, or loading site/data JSON.",
  ["frontend-engineer", "viz-specialist"], ["qa-engineer"], """
  ## Rules
  - Files: `site/index.html`, `site/app.js` (ES module), `site/styles.css`, `site/worker.js`, `site/about.html`. No build step for JS; no framework.
  - Load data with `fetch('/data/<file>.json')`, handle errors with a visible message; never block render on Pyodide.
  - Sections: overview KPIs, entities table, manufacturers, issues & collocations, comment explorer (source filter, synthetic badge), live analyzer, evaluation, About/disclaimer.
  - CSS custom properties for colors (light/dark via `prefers-color-scheme`), system font stack, mobile-first, 16px side gutters, no horizontal scroll at 320px.
  - External scripts only from pinned CDN URLs (Pyodide, Chart.js). Escape any text inserted into the DOM (`textContent`), except our own displaCy HTML fragments.

  ## References
  `docs/04-netlify-architecture.md` §5–6, `knowledge/frontend-engineer/05-06*.md`.
  """)

skill("data-visualization", "Charts for OR Insight",
  "Designing and implementing OR Insight's dashboard charts (Chart.js) for entity sentiment, manufacturers, issues, terms, collocations and evaluation. Use when choosing chart types, colors, labels, or writing chart code.",
  ["viz-specialist"], ["frontend-engineer"], """
  ## Rules
  - Chart.js from a pinned jsDelivr URL. One module per chart in `site/charts/`.
  - Chart choices: horizontal bars for ranked items/terms/collocations (labels readable on phones); diverging bar (−1…+1) for mean VADER compound; stacked 100% bars for pos/neu/neg share; line only for time trends with ≥ 6 points; avoid pies/doughnuts for > 3 categories.
  - Sentiment colors: diverging, colorblind-safe, centered on 0 (neutral grey); never red/green only — add labels/patterns.
  - Always show `n` (mentions) in labels or tooltips; hide items with n < 3 or flag them "low n".
  - Source split (MAUDE vs synthetic) via toggle or side-by-side; synthetic is visually marked.
  - MAUDE wording: "share of reports", never "failure rate" (skill `data-ethics-privacy`).
  - Each chart: title stating the takeaway, axis titles, `role="img"` + `aria-label` on the canvas, and a data table fallback.

  ## References
  `knowledge/viz-specialist/`.
  """)

skill("accessibility-responsive", "Accessibility & responsive layout",
  "WCAG 2.2 AA and phone-width requirements for the OR Insight site. Use when building or reviewing any UI, chart, color or interaction.",
  ["frontend-engineer", "viz-specialist"], ["qa-engineer"], """
  ## Checklist
  - Text contrast ≥ 4.5:1 (large text 3:1); chart marks, focus rings and UI borders ≥ 3:1 (non-text contrast).
  - Color never the only carrier of meaning (sentiment also by sign/label).
  - Everything works by keyboard; visible focus; logical heading order; landmarks (`header`, `main`, `nav`).
  - Form controls have labels; the live analyzer result region uses `aria-live="polite"`; loading state announced.
  - Reflow at 320 CSS px without horizontal scroll (tables scroll inside their own container).
  - Charts: `role="img"`, descriptive `aria-label`, plus an accessible table alternative.
  - Respect `prefers-reduced-motion` (disable chart animation).

  ## References
  `knowledge/frontend-engineer/07-accessibility-basics.md`, `knowledge/viz-specialist/03-04*.md`.
  """)

skill("netlify-build-config", "Netlify build configuration",
  "Configuring OR Insight's Netlify deploy: netlify.toml build command, publish dir, PYTHON_VERSION, headers, Deploy Previews and the Netlify CLI. Use when editing netlify.toml, debugging builds, or deploying.",
  ["deploy-engineer"], ["orchestrator", "frontend-engineer", "qa-engineer"], """
  ## Rules
  - `netlify.toml` at repo root: `[build] publish = "site"`, `command` = NLTK data download to `site/nltk_data` → `python -m zipfile -c nltk_data.zip nltk_data` (in `site/`; `zip` is not in the build image list) → `python pipeline/build_site_data.py`.
  - `[build.environment] PYTHON_VERSION = "3.12"`; dependencies from root `requirements.txt`, which Netlify pip-installs before the build command. The spaCy model is a pinned wheel URL in `requirements.txt` (spaCy's recommendation for automated builds), not `spacy download`.
  - Netlify Functions support JS/TS and Go only — **no Python at request time**. No Functions needed for the MVP.
  - Build must finish well under the 15-min default limit (community-reported); target < 5 min; no openFDA calls during build.
  - Headers: `Cache-Control` short for `/data/*`, long + immutable only for versioned assets.
  - After `nltk.downloader`, assert data exists with `nltk.data.find(...)` (the downloader does not fail the build on errors).
  - Verify with `netlify build` locally when possible, then Deploy Preview; production deploy only from `main`.

  ## References
  `docs/04-netlify-architecture.md`, `knowledge/deploy-engineer/`.
  """)

skill("version-pinning", "Dependency & version pinning",
  "Keeping NLTK, spaCy, the en_core_web_sm model, Python, Pyodide and Chart.js versions pinned and consistent across build and browser. Use when adding/upgrading any dependency or CDN script.",
  ["deploy-engineer"], ["orchestrator", "nltk-expert", "spacy-expert", "frontend-engineer"], """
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
  """)

skill("testing-pytest-playwright", "Testing with pytest & Playwright",
  "Writing OR Insight tests: pytest unit/regression tests for normalization, NLTK and spaCy stages, JSON schema checks, and a Playwright smoke test of the deployed Netlify site. Use when adding or running tests.",
  ["qa-engineer"], ["nltk-expert", "spacy-expert", "frontend-engineer", "deploy-engineer"], """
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
  """)

skill("evaluation-metrics", "Evaluation metrics",
  "Evaluating OR Insight against the hand-labeled gold set: sentiment accuracy and macro-F1 (VADER stock vs tuned), EntityRuler precision/recall/F1 per label, Cohen's kappa. Use when labeling, computing, or reporting metrics.",
  ["qa-engineer"], ["nltk-expert", "spacy-expert", "data-engineer", "viz-specialist"], """
  ## Rules
  - Gold set: 150–200 records, stratified by source and category; two independent annotators; report Cohen's κ for sentiment and adjudicate disagreements.
  - Sentiment: accuracy + **macro-F1** (classes pos/neu/neg) + confusion matrix for (a) stock VADER, (b) VADER + OR lexicon.
  - Entities: exact-span P/R/F1 per label and micro overall (spaCy `Scorer` / `Example`), plus a lenient overlap score clearly labeled.
  - Report per source (MAUDE vs synthetic) and combined; give `n` everywhere.
  - Synthetic `gold_*` labels are template-derived — do not mix them with human gold labels without saying so.
  - Write results to `site/data/eval.json` (skill `json-contract`).

  ## References
  `docs/01-nltk.md` §3, `docs/03-dataset.md` §5, `knowledge/qa-engineer/03-05*.md`.
  """)

skill("git-workflow", "Git workflow & code review",
  "How OR Insight agents branch, commit, review and merge. Use before committing, opening a PR, or reviewing another agent's change.",
  [ "orchestrator"], ["meta-agent", "nltk-expert", "spacy-expert", "data-engineer", "frontend-engineer", "viz-specialist", "deploy-engineer", "qa-engineer"], """
  ## Rules
  - Work on a feature branch `<agent>/<short-task>`; only the Orchestrator merges to `main` (Netlify production deploys from `main`).
  - Touch only files you own (see `docs/expert-roster.md`); cross-owner changes go through the Orchestrator.
  - Small commits, imperative subject ≤ 72 chars, body says *why*. Never commit secrets, `.env`, generated `site/data/`, or `site/nltk_data*`.
  - Before asking for review: tests green (`pytest -q`), pipeline runs, diff self-reviewed.
  - Review checklist: correctness, JSON contract unchanged or coordinated, ethics rules, pins unchanged, tests added.
  - Never force-push `main`; never rewrite another agent's branch.
  """)

skill("task-planning", "Task planning & sequencing",
  "Breaking OR Insight into ordered, owned tasks with clear handoffs following the roster's build phases. Use when planning work, assigning agents, or unblocking dependencies.",
  ["orchestrator"], ["meta-agent"], """
  ## Phases (critical path)
  0. Orchestrator + Meta: plan, agent prompts, JSON contract, repo skeleton.
  1. Data ‖ Deploy: dataset + schema ‖ `netlify.toml` + empty site deploys green.
  2. spaCy → NLTK: patterns/gazetteer first, then NLTK uses them.
  3. Frontend ‖ Viz: dashboard on real JSON ‖ Pyodide live box.
  4. QA: tests, gold-set eval → `eval.json`, Deploy Preview smoke test.
  5. Orchestrator + Meta: final merge, docs, retro.

  ## Rules
  - Each task: owner, inputs, outputs (files), acceptance check, dependencies. One owner per file.
  - Parallelize only tasks with disjoint files; interfaces (JSON contract, `or_patterns.jsonl`, `or_lexicon.json`) are frozen before consumers start.
  - Delegate by naming the agent (e.g. "use the spacy-expert agent to …") with a self-contained brief: goal, files, constraints, done-when.
  - Track status in `docs/PLAN.md`; re-plan when a phase slips rather than overlapping phases.
  """)

skill("agent-design", "Agent & prompt design",
  "Designing and maintaining OR Insight's Claude Code subagents and skills (.claude/agents, .claude/skills), and reviewing team process. Use when creating/editing agent definitions, skills, or the roster, or when the team process drifts.",
  ["meta-agent"], ["orchestrator"], """
  ## Rules (from the official Claude Code docs)
  - Subagents: Markdown with YAML frontmatter in `.claude/agents/`; `name` + `description` required; `tools`, `model` (`sonnet`/`opus`/`haiku`/`inherit`), `skills` (preloaded full content), `memory`, `color` optional. Body = system prompt.
  - Skills: `.claude/skills/<name>/SKILL.md`; `description` says what + when; keep under 500 lines; supporting files referenced from SKILL.md. Skills with `disable-model-invocation: true` cannot be preloaded.
  - Every OR Insight agent: reads `knowledge/<agent>/README.md` and relevant notes **before answering**, lists the skills it owns/uses, states its file ownership and boundaries, and cites `docs/` sources.
  - Model choice: opus for cross-cutting judgment (orchestration, meta, dependency parsing design); sonnet for implementation; haiku for well-specified config work.
  - Keep `docs/expert-roster.md`, `docs/agent-brains.md`, `CLAUDE.md` and `scripts/verify_agents.py` in sync after every change; run the verifier.
  - Process smells to fix: two agents editing one file, duplicated NLTK/spaCy logic, backend creep, ethics drift, unverified claims in docs.

  ## References
  `knowledge/meta-agent/`.
  """)

assert len(S) == 24, len(S)

def matrix():
    m = {a: {"primary": [], "working": []} for a in AGENTS}
    for n, s in S.items():
        for a in s["primary"]:
            m[a]["primary"].append(n)
        for a in s["working"]:
            m[a]["working"].append(n)
    return m

def write():
    for n, s in S.items():
        d = os.path.join(ROOT, ".claude", "skills", n)
        os.makedirs(d, exist_ok=True)
        owners = ", ".join(s["primary"])
        users = ", ".join(s["working"]) or "—"
        fm = (
            "---\n"
            f"name: {n}\n"
            f"description: {json.dumps(s['desc'])}\n"
            "metadata:\n"
            f"  primary-owners: {json.dumps(s['primary'])}\n"
            f"  working-knowledge: {json.dumps(s['working'])}\n"
            "---\n\n"
        )
        body = f"# {s['title']}\n\n**Primary owner(s):** {owners} · **Also used by:** {users}\n\n{s['body']}\n"
        with open(os.path.join(d, "SKILL.md"), "w") as f:
            f.write(fm + body)
    with open(os.path.join(ROOT, "scripts", "skills_matrix.json"), "w") as f:
        json.dump({"skills": {n: {"primary": s["primary"], "working": s["working"]} for n, s in S.items()},
                   "agents": matrix()}, f, indent=2)

if __name__ == "__main__":
    write()
    for a, v in matrix().items():
        print(a, len(v["primary"]) + len(v["working"]), v)
