---
name: git-workflow
description: "How OR Insight agents branch, commit, review and merge. Use before committing, opening a PR, or reviewing another agent's change."
metadata:
  primary-owners: ["orchestrator"]
  working-knowledge: ["meta-agent", "nltk-expert", "spacy-expert", "data-engineer", "frontend-engineer", "viz-specialist", "deploy-engineer", "qa-engineer"]
---

# Git workflow & code review

**Primary owner(s):** orchestrator · **Also used by:** meta-agent, nltk-expert, spacy-expert, data-engineer, frontend-engineer, viz-specialist, deploy-engineer, qa-engineer

## Rules
- Work on a feature branch `<agent>/<short-task>`; only the Orchestrator merges to `main` (Netlify production deploys from `main`).
- Touch only files you own (see `docs/expert-roster.md`); cross-owner changes go through the Orchestrator.
- Small commits, imperative subject ≤ 72 chars, body says *why*. Never commit secrets, `.env`, generated `site/data/`, or `site/nltk_data*`.
- Before asking for review: tests green (`pytest -q`), pipeline runs, diff self-reviewed.
- Review checklist: correctness, JSON contract unchanged or coordinated, ethics rules, pins unchanged, tests added.
- Never force-push `main`; never rewrite another agent's branch.
