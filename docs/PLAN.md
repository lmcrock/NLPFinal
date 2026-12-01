# OR Insight — Task board (owner: Harper, orchestrator)

Status: **all phases done** (2026-12-01). Who did each task and how it was checked: [BUILD-LOG.md](BUILD-LOG.md).

> **Delegation note.** The specialist subagents could not be spawned in this build session (no Agent tool was available to the orchestrator). Every task below was carried out by the Harper session, which loaded the named owner's agent file, skills and knowledge notes and worked under that owner's rules and file boundaries. The **Owner** column is the agent that owns the file under `docs/expert-roster.md`. The **Performed by** column says who actually did the work.

## Phase 0: plan, contract, skeleton
| # | Task | Owner | Performed by | Files | Acceptance check | Status |
|---|---|---|---|---|---|---|
| 0.1 | Task board + JSON contract freeze | orchestrator | Harper | `docs/PLAN.md` | Contract table below | done |
| 0.2 | Repo skeleton | orchestrator | Harper | `pipeline/ site/ tests/ data/` | Layout matches docs/04 §5 | done |

## Phase 1: data ‖ deploy
| # | Task | Owner | Performed by | Files | Acceptance check | Status |
|---|---|---|---|---|---|---|
| 1.1 | Shared `normalize()` | data-engineer / nltk / spacy | Harper as Dex | `pipeline/textnorm.py` | `tests/test_textnorm.py` | done |
| 1.2 | Seeded synthetic feedback (1,400) + gold sample (159) | data-engineer | Harper as Dex | `pipeline/make_synthetic.py`, `data/synthetic/feedback.jsonl`, `data/gold/sample.jsonl` | byte-identical rerun; PHI scan; `tests/test_data.py` | done |
| 1.3 | Optional offline MAUDE tool (no key or no network → exits 0) | data-engineer | Harper as Dex | `pipeline/ingest_maude.py` | `test_ingest_maude_*` | done |
| 1.4 | Ethics scanner | data-engineer | Harper as Dex | `pipeline/ethics.py` | `tests/test_ethics.py` | done |
| 1.5 | Netlify config, pins, ignores, local build, NLTK data pruning | deploy-engineer | Harper as Remy | `netlify.toml`, `requirements.txt`, `.gitignore`, `scripts/build_local.sh`, `scripts/prune_nltk_data.py` | local build reproduces the Netlify command | done |

## Phase 2: spaCy ‖ NLTK → orchestration
| # | Task | Owner | Performed by | Files | Acceptance check | Status |
|---|---|---|---|---|---|---|
| 2.1 | Gazetteer → EntityRuler patterns, issue Matcher patterns, `or_gazetteer.json` | spacy-expert | Harper as Tessa | `pipeline/build_patterns.py`, `data/patterns/*` | `tests/test_spacy.py` pattern cases | done |
| 2.2 | spaCy stage: ruler before `ner`, Matcher, noun chunks, lemmas, aspect pairs, displaCy | spacy-expert | Harper as Tessa | `pipeline/spacy_stage.py` | docs/02 §5 verified pairs as tests | done |
| 2.3 | OR lexicon | nltk-expert | Harper as Lex | `data/lexicon/or_lexicon.json` | before/after numbers in `eval.json` | done |
| 2.4 | Shared NLTK analyzer (build + Pyodide) | nltk-expert | Harper as Lex | `site/py/live_analyzer.py` | `tests/test_nltk.py`, `tests/test_parity.py` | done |
| 2.5 | NLTK stage: FreqDist/CFD, collocations, concordance | nltk-expert | Harper as Lex | `pipeline/nltk_stage.py` | `terms.json`, `collocations.json` schema tests | done |
| 2.6 | Build orchestration + aggregation | orchestrator (contract owner) | Harper | `pipeline/build_site_data.py` | writes every contract file in < 5 min (measured ~5 s) | done |

## Phase 3: frontend ‖ viz
| # | Task | Owner | Performed by | Files | Acceptance check | Status |
|---|---|---|---|---|---|---|
| 3.1 | Dashboard shell, filters, explorer, live box, resources page | frontend-engineer | Harper as Juno | `site/index.html`, `site/resources.html`, `site/app.js`, `site/styles.css` | Playwright smoke | done |
| 3.2 | Pyodide module worker | frontend-engineer | Harper as Juno | `site/worker.js` | live result in Playwright (~5 s with local assets) | done |
| 3.3 | Chart modules, palette, aggregation, table fallbacks | viz-specialist | Harper as Iris | `site/charts/*.js` | 8 charts render; 320 px; dark mode | done |

## Phase 4: QA
| # | Task | Owner | Performed by | Files | Acceptance check | Status |
|---|---|---|---|---|---|---|
| 4.1 | Gold labels (team, one pass) | qa-engineer / data-engineer | Harper as Vera/Dex | `data/gold/gold_labels.jsonl`, `data/README.md` | 159 records, protocol documented | done |
| 4.2 | Evaluation → `eval.json` | qa-engineer | Harper as Vera | `pipeline/evaluate.py` | contract test | done |
| 4.3 | pytest suite | qa-engineer | Harper as Vera | `tests/*.py` | `python3 -m pytest -q`: 53 passed | done |
| 4.4 | Playwright smoke test | qa-engineer | Harper as Vera | `tests/e2e/smoke.mjs` | 26/26 checks | done |

## Phase 5: docs + retro
| # | Task | Owner | Performed by | Files | Status |
|---|---|---|---|---|---|
| 5.1 | README, BUILD-LOG, PLAN | orchestrator | Harper | `README.md`, `docs/BUILD-LOG.md`, `docs/PLAN.md` | done |
| 5.2 | Meta-agent process review | meta-agent | **not run.** It was skipped because of the usage limit; Harper's own retro notes are in BUILD-LOG | — | skipped |

## Contract (frozen): `site/data/` (generated, git-ignored)
| File | Producer | Top-level shape |
|---|---|---|
| `summary.json` | build_site_data | `{generated_at, n_comments, is_synthetic_only, data_sources:{synthetic,maude}, counts:{by_source,by_category,by_role,by_service_line}, sentiment:{pos,neu,neg}, mean_compound, or_lexicon_effect, versions, timings_seconds}` |
| `comments.json` | all stages | `[{id,source,is_synthetic,date,category,role,service_line,procedure_type,item_id,manufacturer,rating,text,compound,label,stock_compound,sentences:[{text,compound}],keywords,gazetteer_entities,entities:[{start,end,label,id,text}],issues,issue_spans,aspects:[{entity_id,label,aspect_text,opinion,negated,score,method}],noun_chunks,lemmas}]` (entity offsets index `text`) |
| `entities.json` | spaCy + NLTK | `[{id,label,name,mentions,n_aspects,mean_compound,pos,neu,neg,top_issues,top_manufacturers,by_source,methods,low_n}]` |
| `manufacturers.json` | spaCy + NLTK | `[{name,is_fictional,mentions,mean_compound,pos,neu,neg,share_negative,top_items,top_issues,by_source}]` |
| `issues.json` | spaCy Matcher | `[{id,name,count,share_of_comments,mean_compound,by_category,by_source,top_items,surface_forms}]` (contract addition, Harper) |
| `terms.json` | NLTK | `{overall,negative,positive:[{term,count}], by_category,by_role,by_service_line,by_manufacturer,by_source:{key:[...]}, concordance, n_tokens, vocabulary}` |
| `collocations.json` | NLTK | `[{ngram,count,score,measure,n,source,category,polarity,n_docs}]` |
| `linguistics.json` | spaCy | `{pipeline,model,spacy_version,label_counts,aspect_methods,noun_chunk_candidates,top_lemmas,issue_lemma_forms,gazetteer_agreement,displacy:[...]}` (contract addition, Harper) |
| `displacy/<id>.html`, `displacy/<id>_dep.html` | spaCy | static displaCy fragments |
| `eval.json` | QA | `{team_gold,vader_stock,vader_tuned,ruler:{per_label,micro,lenient_overlap_micro},kappa,disagreements_team_vs_tuned,template_derived}` |
| `or_lexicon.json`, `or_gazetteer.json`, `or_catalog.json` | NLTK / spaCy | shared with the Pyodide live analyzer |

Also generated: `site/nltk_data.zip`, `site/py/textnorm.py` (a verbatim copy of `pipeline/textnorm.py`).
