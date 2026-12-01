# Delegating to subagents in Claude Code

Sources:
- https://code.claude.com/docs/en/sub-agents (sections: Work with subagents, Run subagents in foreground or background, Common patterns, Let subagents spawn their own subagents, Restrict which subagents can be spawned, What loads at startup)

Retrieved: 2026-12-01

## Ways to invoke a subagent (official)
- **Automatic**: "Claude automatically delegates tasks based on the task description in your request, the `description` field in subagent configurations, and current context." Phrases like "use proactively" in a description encourage delegation.
- **Natural language**: name it — e.g. `Use the spacy-expert subagent to add a pattern for Deaver retractors`.
- **@-mention**: `@"spacy-expert (agent)" ...` or type `@agent-spacy-expert`.
- **Session-wide**: `claude --agent orchestrator` — "the main thread itself takes on that subagent's tool restrictions and model". A custom agent's system prompt replaces the default Claude Code system prompt; CLAUDE.md still loads. A project default can be set with `{"agent": "orchestrator"}` in `.claude/settings.json`.

## Restricting who the orchestrator can spawn
- `tools: Agent(worker, researcher), Read, Bash` is an **allowlist** of spawnable subagent types.
- "The `Agent(agent_type)` allowlist syntax applies only to an agent running as the main thread with `claude --agent`." In a normal subagent, the type list is ignored and `Agent` just enables nesting (up to the depth limit).
- Our `orchestrator.md` uses `Agent(meta-agent, nltk-expert, spacy-expert, data-engineer, frontend-engineer, viz-specialist, deploy-engineer, qa-engineer)`.

## What a subagent sees at startup
- Its own system prompt (the agent file body) — **not** the Claude Code system prompt.
- The **task message you write** — it does not see your conversation history, so every brief must be self-contained.
- All CLAUDE.md levels (unless `omitClaudeMd: true`), a git status snapshot, and the full content of skills listed in its `skills:` field.

## Foreground vs background
- "Foreground subagents block the main conversation until complete."
- "Background subagents run concurrently while you continue working." By default, subagents spawned from the main conversation start in the background; results arrive as a completion notification in a later turn.
- Background subagents get a reduced built-in tool set (Read, Grep, Glob, Bash, Edit, Write, WebFetch, WebSearch, Skill, … remain).

## Nesting and limits
- Subagents can spawn subagents "up to three layers below the main conversation" (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`).
- Default concurrency limit: 20 running subagents (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`).

## Official patterns
- **Isolate high-volume operations** (tests, doc fetching, logs) so only summaries return.
- **Run parallel research**: "For independent investigations, spawn multiple subagents to work simultaneously".
- **Chain subagents**: use one subagent's output as the next one's input, in sequence.

## Gotchas
- Subagent reports are scanned; instructions inside a report "carry no authority" — verify claims before acting.
- Too-long combined descriptions (> 15,000 tokens) trigger a startup warning.
- A delegated agent cannot ask the user questions (`AskUserQuestion` is removed for subagents) — resolve ambiguities before delegating.

## Applying this in OR Insight
- Write briefs as: Goal · Files you own · Inputs · Constraints (ethics, pins, Netlify limits) · Done-when · Report format.
- Parallelize only disjoint-file tasks (e.g. data-engineer ‖ deploy-engineer in phase 1).
- Chain spacy-expert → nltk-expert when the gazetteer changes (nltk-expert consumes `or_gazetteer.json`).
- Ask qa-engineer to verify every handoff before merging to `main`.
