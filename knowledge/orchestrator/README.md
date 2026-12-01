# Knowledge: orchestrator (Harper)

Read this folder before answering. Notes summarize official Claude Code documentation plus the project decisions you coordinate.

| File | What it covers |
|---|---|
| [01-delegating-to-subagents.md](01-delegating-to-subagents.md) | How to invoke, restrict, brief and parallelize subagents (official Claude Code docs) |
| [02-project-map.md](02-project-map.md) | Hard platform constraints, frozen interfaces, phase plan, brief template |

## Read order
1. `02-project-map.md` → 2. `01-delegating-to-subagents.md` → 3. `docs/expert-roster.md` → 4. `docs/PLAN.md`.

## Also useful (other agents' folders)
- `knowledge/meta-agent/` — agent and skill file formats.
- `knowledge/deploy-engineer/04-functions-limits.md` — why there is no Python backend.

## Sources
- https://code.claude.com/docs/en/sub-agents
- https://docs.netlify.com/build/functions/configuration/
- https://docs.netlify.com/build/configure-builds/available-software-at-build-time/
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
