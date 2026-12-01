# OR Insight — Build log

Build date: 2026-12-01. Round 1 orchestrated by **Harper** (`orchestrator`, opus); round 2 coordinated by the main Claude session. Task board and contract: [PLAN.md](PLAN.md).

## Who actually performed each task (summary)

"Owner" = the agent whose role and files the task belongs to. "Performer" = what actually ran.

| Stage | Commits | Owner(s) | Performer | Native subagent? |
|---|---|---|---|---|
| Before round 1: agents, skills, docs, knowledge notes | `bc84f1c`…`92ec459` | meta-agent / all | Main Claude session (not an agent); 7 general-purpose research subagents wrote the `knowledge/` folders | No (project agents not yet registered as native types) |
| Round 1: build, all phases 0–5 | `f601914`, `c7eb65e` | Harper, Dex, Remy, Tessa, Lex, Juno, Iris, Vera | **Harper only** (general-purpose Opus subagent that loaded `orchestrator.md`; no Agent tool, so no specialists spawned) | No |
| Round 2: data fix | `5f53ca4` | Dex · data-engineer | Dex | Yes, invoked from main session |
| Round 2: specialist reviews | `3d88e5d` | Lex, Tessa, Juno, Iris, Remy, Vera | Each named specialist did its own work | Yes, invoked from main session |
| Round 2: coordination + verification | — | Harper · orchestrator | Main session as coordinator (Harper not re-invoked) | — |
| Process review | uncommitted | Quinn · meta-agent | Quinn | Yes |

## Round 1 detail: owner vs performer

The user asked for each task to be delegated to the specialist subagents. In this build session that was **not possible**. The project agents could not be registered as native agent types. The orchestrator session itself (a general-purpose subagent loaded with `orchestrator.md`) had **no Agent tool**, so it could not spawn Dex, Lex, Tessa, Juno, Iris, Remy, Vera or Quinn.

What happened instead, task by task:
1. Harper read the owning agent's definition (`.claude/agents/<agent>.md`), its skills, and its `knowledge/<agent>/` notes.
2. Harper did the work inside that owner's file boundaries and rules.

The log therefore names both:
- the **owner**: the agent whose role and files the task belongs to;
- the **performer**: always *Harper, Claude Opus*, acting in the owner's role.

No specialist subagent ran. The work is recorded under the owner's name to show which rules were applied, not to claim that a separate agent did it. Model column = the owner's frontmatter model / the model that actually ran.

## Round 1 phase log

| Phase | Owner (persona · agent · model) | Performed by | Task | Files | Verification |
|---|---|---|---|---|---|
| 0 | Harper · orchestrator · opus | Harper (Opus) | Plan, repo skeleton, freeze JSON contract | `docs/PLAN.md`, dirs | Contract table in PLAN.md; `tests/test_contract.py` |
| 1 | Dex · data-engineer · sonnet | Harper (Opus) | Shared `normalize()`, `clean()`, `spacy_text()` (offset-preserving sentence-casing) | `pipeline/textnorm.py` | `tests/test_textnorm.py` (OR 4 vs "or", redactions, ALL CAPS, abbreviations) |
| 1 | Dex · data-engineer · sonnet | Harper (Opus) | 1,400 seeded synthetic records (`Random(42)`), 8 fictional makers, typo/CAPS noise, ~11% workflow comments; stratified 159-record gold sample | `pipeline/make_synthetic.py`, `data/synthetic/feedback.jsonl`, `data/gold/sample.jsonl` | Byte-identical rerun (md5 checked; `test_reproducible_byte_identical`); PHI scan passes; brand-name scan |
| 1 | Dex · data-engineer · sonnet | Harper (Opus) | Optional offline openFDA tool; drops `patient`, strips redactions, dedups, PHI-scans | `pipeline/ingest_maude.py` | Exits 0 without a key or network (`test_ingest_maude_*`). Never run against api.fda.gov (unreachable here; openFDA needs a key) |
| 1 | Dex · data-engineer · sonnet | Harper (Opus) | PHI / banned-wording scanner | `pipeline/ethics.py` | `tests/test_ethics.py` |
| 1 | Remy · deploy-engineer · haiku | Harper (Opus) | `netlify.toml` (publish `site`, Python 3.12, NLTK download → prune → `nltk.data.find` → `python -m zipfile -c` → pipeline), pins, `.gitignore`, local build script, NLTK-data pruning (zip 8.8 MB → 0.2 MB) | `netlify.toml`, `requirements.txt`, `.gitignore`, `scripts/build_local.sh`, `scripts/prune_nltk_data.py` | `bash scripts/build_local.sh` ran green. `spacy==3.8.18` cp312 manylinux_2_28 wheel confirmed with `pip download`. Netlify itself not run (no account access) |
| 2 | Tessa · spacy-expert · opus | Harper (Opus) | Vocabulary (49 items, 8 fictional makers, 16 issue types) → 255 EntityRuler patterns, issue Matcher patterns, 365-key NLTK gazetteer, catalog | `pipeline/build_patterns.py`, `data/patterns/*` | `tests/test_spacy.py` (positive + near-miss cases) |
| 2 | Tessa · spacy-expert · opus | Harper (Opus) | spaCy stage: ruler `before="ner"` + `overwrite_ents`, Matcher, noun chunks, lemmas, aspect↔opinion (amod, acomp, verb subj/obj, conj, light verb→xcomp incl. own-subject clauses), sentence fallback, 8 displaCy showcases + stock-NER comparison | `pipeline/spacy_stage.py` | docs/02 §5 verified pairs as regression tests; Kelly→INSTRUMENT, not PERSON |
| 2 | Lex · nltk-expert · sonnet | Harper (Opus) | OR lexicon (99 entries): neutralizes cut/block/trauma/tumor/pressure/pain; domain negatives; "fire"/"work"/"lock" set slightly positive so "did not fire / did not work" scores negative | `data/lexicon/or_lexicon.json` | Team gold: accuracy 0.553 → 0.730, macro-F1 0.557 → 0.697 |
| 2 | Lex · nltk-expert · sonnet | Harper (Opus) | Shared analyzer: tokenize, stopword policy (negations kept), edit-distance spelling correction to gazetteer words, MWETokenizer, VADER stock + tuned per sentence/comment, issue keywords, lexicon hits | `site/py/live_analyzer.py` | `tests/test_nltk.py`; `tests/test_parity.py` (20 comments: live == build) |
| 2 | Lex · nltk-expert · sonnet | Harper (Opus) | FreqDist/CFD (category, role, service line, maker, source), bigram/trigram collocations (from_documents, freq ≥ 3, LR + PMI), concordance | `pipeline/nltk_stage.py` | Contract + NLTK tests |
| 2 | Harper · orchestrator · opus | Harper (Opus) | Orchestration/aggregation; added `issues.json` + `linguistics.json` to the contract; gazetteer-vs-spaCy agreement metric | `pipeline/build_site_data.py` | Full build ~5 s locally (~35 s incl. NLTK download) |
| 3 | Juno · frontend-engineer · sonnet | Harper (Opus) | Dashboard, filters, KPIs, spaCy panel, evaluation panel, comment explorer (highlighting, pagination, chart-click filters), live box, resources page, theme toggle | `site/index.html`, `site/resources.html`, `site/app.js`, `site/styles.css` | Playwright: 320 px, no horizontal scroll, dark mode, no console errors |
| 3 | Juno · frontend-engineer · sonnet | Harper (Opus) | Module Web Worker: Pyodide 314.0.8, `loadPackage("nltk")`, `unpackArchive` of `nltk_data.zip`, loads the same Python files | `site/worker.js` | Playwright live result in ~5 s (routed local Pyodide/Chart.js copies) |
| 3 | Iris · viz-specialist · sonnet | Harper (Opus) | 8 chart modules + aggregation + palette (blue/grey/orange diverging, n in labels, low-n hidden, table fallbacks, aria-labels) | `site/charts/*.js` | All 8 `Chart.getChart` instances present; clicking an issue bar filters the explorer |
| 4 | Vera/Dex · qa/data · sonnet | Harper (Opus) | Team gold labels: 159 records, one pass, text only (protocol in `data/README.md`) | `data/gold/gold_labels.jsonl` | `test_gold_set` |
| 4 | Vera · qa-engineer · sonnet | Harper (Opus) | Evaluation: accuracy, macro-F1, confusion; exact + lenient span P/R/F1; kappa (team vs template); issue P/R/F1 | `pipeline/evaluate.py` | `eval.json` contract test |
| 4 | Vera · qa-engineer · sonnet | Harper (Opus) | pytest suite (8 files) and Playwright smoke (26 checks) | `tests/` | 53 passed; 26/26 checks |
| 5 | Harper · orchestrator · opus | Harper (Opus) | README, PLAN, BUILD-LOG | docs | — |
| 5 | Quinn · meta-agent · opus | — | Process review | — | Skipped in round 1 (usage limit); done after round 2, see "Process retro (Quinn)" |

## Fix loops (QA → owner)
- **Lex (live_analyzer):** QA found that `content_tokens` dropped `or_room_4` (digits) and the kept negation `n't` (not alphabetic). Fixed with a word regex plus the KEEP set. One test input was corrected: "didn't fire" is deliberately kept whole as the issue MWE `did_n't_fire`.
- **Tessa (spacy_stage):** "kept misfiring and the monitor was flickering" attached the second clause to the wrong subject. The xcomp/ccomp branch now uses the clause's own subject.
- **Lex (lexicon):** "did not work", "OR table would not lower" and "stopped working" were scored backwards. Fixes: `work`/`lock`/`stick`/`seat` +0.5–0.8, `lower` 0.0, `stopped` −1.2.
  - The `stopped` change came **after** reading gold-set disagreements. Its gold-set effect was 0.000 (template-derived accuracy 0.721 → 0.723). It is recorded here as possible test-set leakage.
- **Remy (build):** `spacy.blank("en")` was re-created on every pattern because `dict.setdefault` evaluates its argument. Fixing it cut the build from 30 s to 5 s.
- **Tessa (patterns):** removed a hand-added typo variant ("metzenbalm scissors"). Misspellings are now handled by the NLTK edit-distance correction, so the "fuzzy" label is real.

## Results
- **pytest:** 53 passed (~2.5 s).
- **Playwright smoke:** 26/26 checks (`VENDOR_DIR=… node tests/e2e/smoke.mjs`).
- **Sentiment, team gold (n=159):**
  - stock VADER: accuracy 0.553, macro-F1 0.557;
  - VADER + OR lexicon: accuracy 0.730, macro-F1 0.697.
- **Sentiment, template-derived (n=1,400):**
  - stock VADER: accuracy 0.561, macro-F1 0.555;
  - VADER + OR lexicon: accuracy 0.723, macro-F1 0.685.
- **EntityRuler, team gold:**
  - exact micro P 0.972, R 0.976, F1 0.974; lenient overlap F1 0.988;
  - per-label F1: INSTRUMENT 1.000, SUPPLY 0.981, EQUIPMENT 0.953, MANUFACTURER 0.953.
- **Issue Matcher vs template ids:** P 0.911, R 0.765, F1 0.832.
- **κ, team vs template:** 0.969. This is label-source agreement, not inter-annotator κ.
- **Live gazetteer vs build EntityRuler:** F1 0.994 (P 0.988, R 1.000).

## Decisions (made without the user; recorded here)
1. No MAUDE snapshot is committed. The build and UI run on synthetic data only and say so. `ingest_maude.py` is offline and optional.
2. Gold sentiment for "praise but complaint" comments is `neutral` (mixed). Faint praise ("was fine, but…") is `negative`.
3. Instrument trays/sets are labeled EQUIPMENT, following the catalog.
4. spaCy runs on offset-preserving sentence-cased text. NLTK runs on `normalize()` text. Sentence scores use the display sentences, normalized before scoring.
5. A test-only `VENDOR_DIR` routes the CDN URLs to local copies inside Playwright. The site always uses the pinned jsDelivr URLs.

## Round 2: specialist reviews (commits `5f53ca4`, `3d88e5d`)

Each specialist ran as a **native project subagent** invoked directly from the main session and did its own work. The main session acted as coordinator in place of Harper, who was not re-invoked. The round-1 results above are historical; round-2 numbers are below.

| Owner (performer) | Work and findings |
|---|---|
| Dex · data-engineer | Replaced the fictional manufacturers with "Synthetic Mfr A–H". Generation stays byte-reproducible through internal RNG-compat constants, so the gold labels stay valid. Was cut off once by an API rate limit and resumed. |
| Lex · nltk-expert | Found the ALL-CAPS "OR" conjunction bug (bare "OR" in caps text became `operating_room`). The coordinator approved the fix to the shared `textnorm.py`; Lex fixed it with a test. Explained the +0.224 score as VADER's negation window. Flagged "fire" = +0.8 in the lexicon (left unchanged). |
| Tessa · spacy-expert | Removed false positives from bare "kelly" (surnames) and verb "pan"; added tests. Noted that live mode (gazetteer, no spaCy) can't do the NOUN check. |
| Juno · frontend-engineer | Review passed. Added the synthetic-only note on the manufacturers panel and the label-source note on the evaluation panel. |
| Iris · viz-specialist | Near-zero bar borders, stacked segment borders, low-n labels. |
| Remy · deploy-engineer | Removed the hardcoded sandbox CA path from `build_local.sh`. Open: spacy pinned exact before the first green Netlify build (accepted by the coordinator); the duplicate `site/nltk_data` folder is published. |
| Vera · qa-engineer | Second annotator (an LLM) labeled 64 of 159 gold records blind: κ = 1.000. This is agreement between two LLM agents on unambiguous templates; the mixed→neutral rule was the only judgment call. Leakage ablation (acc/macro-F1): full 0.730/0.697; without `stopped` 0.730/0.697; without stopped, work, lock, stick, seat, lower 0.723/0.691; stock 0.553/0.557. The lexicon gain survives. All gold is synthetic and the tuned numbers are in-sample. |

**Verification (main session):** full rebuild OK; **57 pytest passed**; Playwright smoke 26/26.

## Process retro (Quinn, meta-agent)

What went wrong, and why:
- **Nested delegation was impossible.** Harper, run as a subagent, had no Agent tool (observed in round 1; see https://code.claude.com/docs/en/sub-agents), so it could not delegate; `orchestrator.md` assumed it could. Round 1 became one performer in eight roles.
- **Agents not registered natively at first.** The definitions were created mid-session, so they were not available as native types until later; round 1 fell back to general-purpose + "load the .md".
- **One performer in every role → in-sample evaluation.** The same session wrote the templates, the lexicon and the gold labels, and tuned on the gold disagreements. Round 2's second annotator was also an LLM (κ 1.000 on easy templates), so independence is still unproven.
- **Rate-limit interruption.** Dex was cut off mid-task and resumed; work was recoverable only because the generation is deterministic and checked by md5.
- **Parallel agents vs shared generated files.** Parallel specialists shared generated files (`or_patterns.jsonl`, `or_gazetteer.json`, `site/data/`) that any build rewrites. The no-build rule (specialists edit sources and tests only; the coordinator runs one build at the end) prevented collisions.
- **Good:** native specialists found real bugs Harper missed (caps "OR", "kelly"/"pan"), which supports real delegation over role-play.

What to change (recommendations to the orchestrator; agent/skill edits not made here):
- Run the orchestrator as the **main session** (`claude --agent orchestrator`) so it can spawn specialists; add a pre-flight line to `orchestrator.md`: "if no Agent tool, stop and say so".
- Add the no-build rule for parallel specialists to `task-planning` (generated files are written only by the coordinator's final build).
- Get a **human** second annotator, and add real MAUDE records to the gold set, so κ and accuracy are not in-sample on synthetic templates.
- Lex to review "fire" (+0.8) in `or_lexicon.json` with a held-out check; Remy to drop the duplicate published `site/nltk_data`; Vera to add an `eval.json` key test for the new second-annotator and ablation keys.
- Wording: rename "team gold" to "team labels (synthetic, LLM-labeled)" on the evaluation panel and in README.

## Round 1 retro (Harper; written before the meta-agent review)
- **Biggest process gap:** delegation. The orchestrator definition assumes `Agent(...)` is available, but a nested general-purpose session does not get it. Recommendation for Quinn: if the orchestrator cannot spawn agents, it should say so before Phase 0, and the main session should spawn the specialists itself.
- **Good:** one shared analyzer module for build and Pyodide made parity a test rather than a hope (live == build on all 20 sampled comments).
- **Risks:**
  - The gold set was labeled by the same session that wrote the templates and the lexicon (κ 0.969 with template intent). A second human annotator is needed for a credible κ.
  - Fictional manufacturer names were not web-checked against real companies.
  - The Netlify deploy itself was not run from this sandbox.


## Round 3: post-deployment QA pass (2026-12-01)

The user manually tested https://or-insight.netlify.app/ and reported 9 observations. The main Claude Code session coordinated; specialists ran as **native subagents**.

| Agent | Performed | Changes |
|---|---|---|
| Main session | Reproduced issues; Resources-page wording; link check; rebuild + tests + smoke; docs | Found causes: `please` = +1.3 and `alarming` = −0.5 in stock VADER; `lexicon_hits` scanned MWE-merged tokens (`did_not_fire`, `wet_pack`), hiding `fire`/`wet`; `!!!` split into a lone `!` sentence |
| Lex · nltk-expert | NLTK fixes | Lexicon: clog/clogs/clogged/clogging, alarming/alarmed/alarms −1.8, please 0.0. `lexicon_hits` now scans VADER-style words and marks negation; new `lexicon_note`; punctuation-only sentences merged; new `issue_alert` / `overall_vs_issue`; analyzer 1.1.0; 6 regression tests |
| Tessa · spacy-expert | spaCy patterns | INSTRUMENT `arthroscopic_shaver` (arthroscopic shaver, shaver, handpiece, blade), SUPPLY `suction_tubing`, ISSUE `clog` (lemma + forms, "blocked"), exported to the live gazetteer; 4 regression tests. spaCy sentences are not displayed, so no "!" issue there |
| Juno · frontend-engineer | UI | "⚠ Reported issues" callout and "Overall tone is positive, but an equipment/supply issue was reported" note in the live panel; "positive tone · issue reported" badge in the explorer; lexicon note shown |

**Verification (main session):** full rebuild OK; 67 pytest passed; Playwright smoke 27/27 with routed CDN assets (after the main session fixed a `lexHits` use-before-declaration bug in Juno's app.js change that blocked live results; a new smoke check asserts the issue callout). Build and live share `live_analyzer.py` (parity tests pass) and the spaCy-exported gazetteer.

**Metrics after round 3** (159 synthetic, LLM-labeled comments): stock VADER 0.553 / 0.557; tuned 0.761 / 0.733 (was 0.730 / 0.697). The new entries came from manual testing, not from the labels, but were added after the evaluation existed: in-sample.

**Known limitations kept:**
- Live issue callouts list all entities in the comment as "related"; the live analyzer does not link an issue to a specific entity (only build-time spaCy dependency pairs do).
- The live tagger cannot check part of speech ("pan the camera").
- `fire` is +0.8 by design ("stapler fired" = worked), so "did not fire" is negative, correctly explained by the lexicon note.
- No human labels, no real MAUDE comments.
- External Resources links could not be re-fetched from the sandbox; all were read earlier by the research agents and cited in `knowledge/`.
