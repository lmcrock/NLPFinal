# OR Insight: Claude Code team guide

OR Insight is a **Surgical Supply Feedback Analyzer**, an NLP final project. It analyzes operating-room staff feedback about surgical instruments, supplies, equipment, manufacturers and workflow using **both NLTK and spaCy**, and deploys to **Netlify**.

## Architecture (fixed; see `docs/04-netlify-architecture.md`)
- **Netlify build (Python 3.12):** the full NLTK + spaCy pipeline runs once and writes static JSON to `site/data/`.
- **Static site** (`site/`, vanilla HTML/CSS/JS + Chart.js) reads that JSON.
- **Live box:** Pyodide 314.0.8 in a **module** Web Worker runs NLTK 3.9.4 in the browser. spaCy is **not** available in Pyodide; live mode uses the spaCy-exported gazetteer.
- **Not possible on Netlify:** Python Functions (Functions are JS/TS/Go only), servers, databases.

## The team (`.claude/agents/`)
| Agent | Name | Model | Owns |
|---|---|---|---|
| `orchestrator` | Harper | opus | plan, task assignment, JSON contract, merges to `main` |
| `meta-agent` | Quinn | opus | agent/skill definitions, process reviews, ethics consistency |
| `nltk-expert` | Lex | sonnet | tokenizing, stopwords, VADER + OR lexicon, FreqDist, collocations, Pyodide analyzer logic |
| `spacy-expert` | Tessa | opus | EntityRuler gazetteer, entities, noun chunks, lemmas, aspect↔opinion parsing, displaCy |
| `data-engineer` | Dex | sonnet | MAUDE snapshot, synthetic feedback, unified schema, gold sample |
| `frontend-engineer` | Juno | sonnet | static site shell, Pyodide Web Worker |
| `viz-specialist` | Iris | sonnet | Chart.js charts, honest labels, displaCy embedding |
| `deploy-engineer` | Remy | haiku | `netlify.toml`, `requirements.txt` pins, build |
| `qa-engineer` | Vera | sonnet | pytest, ethics/schema/parity tests, gold-set metrics, Playwright smoke test |

Personalities and model rationale: `docs/agent-brains.md`. Ownership and the skills matrix: `docs/expert-roster.md`.

**How to use it:** for multi-role work, start with the orchestrator (`claude --agent orchestrator`, or "use the orchestrator agent to …"). For focused work, name the specialist ("use the spacy-expert agent to add a pattern for Deaver retractors").

## How each agent works
1. **Reads its knowledge folder first.** `knowledge/<agent>/README.md` plus the relevant notes, which are summaries of official docs with source links.
2. **Preloads its skills.** The `skills:` list injects `.claude/skills/<skill>/SKILL.md`: 24 team-rule skills, each with primary owners and working-knowledge users.
3. Cites the knowledge note, doc, or source URL it relied on.

## Rules for everyone
- **Ethics (never break):** no PHI; drop MAUDE patient data; synthetic complaints use fictional manufacturers only; every synthetic record is marked `is_synthetic: true`; say "share of reports", never "failure rate".
- **Pins:** Python 3.12, `nltk==3.9.4` (must equal Pyodide's NLTK), spaCy 3.8 with the `en_core_web_sm` 3.8.0 wheel URL, Pyodide 314.0.8, Chart.js 4.6.2. No "latest" URLs.
- **No network during the Netlify build.** openFDA data comes from a committed snapshot.
- **One owner per file.** Changes to shared interfaces (JSON contract, `or_patterns.jsonl`, `or_lexicon.json`, `textnorm.py`) go through the orchestrator.
- Never skip or weaken tests to get green.

## Changing the team
Agents and skills are generated. Edit the data in the generators, then regenerate and verify:
```bash
python3 scripts/gen_skills.py && python3 scripts/gen_agents.py && python3 scripts/verify_agents.py
```
The verifier needs `pyyaml`. The meta-agent owns this process.

## Map
- `docs/`: research (`01-nltk`, `02-spacy`, `03-dataset`, `04-netlify-architecture`), `expert-roster.md`, `agent-brains.md`
- `knowledge/<agent>/`: official-doc reference notes per agent
- `.claude/agents/`, `.claude/skills/`: the team configuration
- `scripts/`: generators, `skills_matrix.json`, verifier
