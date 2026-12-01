# Knowledge: meta-agent (Quinn)

Read this folder before answering. Notes summarize the official Claude Code docs on subagents and skills, plus the team's process checklist.

| File | What it covers |
|---|---|
| [01-subagent-files.md](01-subagent-files.md) | `.claude/agents/*.md` format, frontmatter fields, skipped files, models, preloaded skills |
| [02-skill-files.md](02-skill-files.md) | `.claude/skills/<name>/SKILL.md` format, frontmatter, content guidance |
| [03-process-review.md](03-process-review.md) | Phase-end review checklist and fixes |

## Read order
01 → 02 → 03, then `docs/expert-roster.md` and `docs/agent-brains.md`.

## Tools you maintain
- `scripts/gen_skills.py` → `.claude/skills/*` + `scripts/skills_matrix.json`
- `scripts/gen_agents.py` → `.claude/agents/*` + `docs/agent-brains.md`
- `scripts/verify_agents.py` → configuration check

## Sources
- https://code.claude.com/docs/en/sub-agents
- https://code.claude.com/docs/en/skills
