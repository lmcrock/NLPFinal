# OR Insight project map (for planning)

Sources (project): `docs/README.md`, `docs/expert-roster.md`, `docs/04-netlify-architecture.md` §5–6, `docs/03-dataset.md` §4.
Official sources behind the constraints:
- Netlify Functions languages/limits: https://docs.netlify.com/build/functions/configuration/
- Netlify build software (Python, Ubuntu 24.04): https://docs.netlify.com/build/configure-builds/available-software-at-build-time/
- Pyodide packages (nltk present, spaCy absent): https://pyodide.org/en/stable/usage/packages-in-pyodide.html

Retrieved: 2026-12-01

## Hard constraints (do not plan around them)
| Constraint | Consequence |
|---|---|
| Netlify Functions = JS/TS + Go only | No Python at request time; all NLP runs at build time or in Pyodide |
| spaCy not in Pyodide | Live box = NLTK + spaCy-exported gazetteer; full spaCy output is pre-computed |
| Build time limit (15 min default, community-reported) | Pipeline target < 5 min; no openFDA calls during build |
| No PHI, fictional synthetic manufacturers | Ethics gate on every data/text/chart change |

## Interfaces the orchestrator freezes before consumers start
1. Unified record schema (`docs/03-dataset.md` §4) — producer: data-engineer.
2. `data/patterns/or_patterns.jsonl` + `site/data/or_gazetteer.json` — producer: spacy-expert.
3. `data/lexicon/or_lexicon.json` — producer: nltk-expert.
4. JSON contract (`site/data/*.json`) — owner: orchestrator (skill `json-contract`).

## Phase plan
| Phase | Agents (parallel ‖) | Exit check |
|---|---|---|
| 0 | orchestrator + meta-agent | PLAN.md, contract, repo skeleton committed |
| 1 | data-engineer ‖ deploy-engineer | snapshot + synthetic data; empty site deploys green on Netlify |
| 2 | spacy-expert → nltk-expert | pipeline writes all contract files locally in < 5 min |
| 3 | frontend-engineer ‖ viz-specialist | dashboard + live box work at 320px |
| 4 | qa-engineer | pytest green, eval.json, Playwright on Deploy Preview |
| 5 | orchestrator + meta-agent | merged to main, docs + retro |

## Brief template
```
Goal: …
You own: <files>
Inputs: <files/contracts, versions>
Constraints: Netlify static + build-time Python; ethics rules; pins (nltk 3.9.4, spaCy 3.8, Python 3.12)
Done when: <test/command/output>
Report: one-line summary, files changed, verification, open questions
```

## Applying this in OR Insight
- Keep `docs/PLAN.md` as the single task board (task, owner, status, blocking).
- Any change to a frozen interface = one coordinated change touching producer, consumer, skill doc and QA schema test.
