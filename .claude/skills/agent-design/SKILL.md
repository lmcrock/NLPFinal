---
name: agent-design
description: "Designing and maintaining OR Insight's Claude Code subagents and skills (.claude/agents, .claude/skills), and reviewing team process. Use when creating/editing agent definitions, skills, or the roster, or when the team process drifts."
metadata:
  primary-owners: ["meta-agent"]
  working-knowledge: ["orchestrator"]
---

# Agent & prompt design

**Primary owner(s):** meta-agent · **Also used by:** orchestrator

## Rules (from the official Claude Code docs)
- Subagents: Markdown with YAML frontmatter in `.claude/agents/`; `name` + `description` required; `tools`, `model` (`sonnet`/`opus`/`haiku`/`inherit`), `skills` (preloaded full content), `memory`, `color` optional. Body = system prompt.
- Skills: `.claude/skills/<name>/SKILL.md`; `description` says what + when; keep under 500 lines; supporting files referenced from SKILL.md. Skills with `disable-model-invocation: true` cannot be preloaded.
- Every OR Insight agent: reads `knowledge/<agent>/README.md` and relevant notes **before answering**, lists the skills it owns/uses, states its file ownership and boundaries, and cites `docs/` sources.
- Model choice: opus for cross-cutting judgment (orchestration, meta, dependency parsing design); sonnet for implementation; haiku for well-specified config work.
- Keep `docs/expert-roster.md`, `docs/agent-brains.md`, `CLAUDE.md` and `scripts/verify_agents.py` in sync after every change; run the verifier.
- Process smells to fix: two agents editing one file, duplicated NLTK/spaCy logic, backend creep, ethics drift, unverified claims in docs.

## References
`knowledge/meta-agent/`.
