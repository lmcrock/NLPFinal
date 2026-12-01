# Process review checklist for the OR Insight agent team

Sources:
- https://code.claude.com/docs/en/sub-agents ("Choose between subagents and main conversation", "Common patterns")
- Project: `docs/expert-roster.md`, `docs/agent-brains.md`, `CLAUDE.md`

Retrieved: 2026-12-01

## When to use a subagent (official guidance, paraphrased with quotes)
- Isolate high-volume output (tests, doc fetching) so "only the relevant summary returns".
- "For independent investigations, spawn multiple subagents to work simultaneously."
- Chain subagents for multi-step workflows; keep quick, iterative back-and-forth in the main conversation.

## Phase-end review (run after every phase)
1. **Ownership**: did any two agents edit the same file? (`git log --format='%an %s' -- <file>`)
2. **Duplication**: is normalization or the gazetteer re-implemented anywhere instead of imported/exported?
3. **Scope creep**: any Python Function, server, database or unpinned CDN URL proposed?
4. **Ethics**: real brand in synthetic data, "failure rate" wording, PHI-like strings?
5. **Unverified claims**: does a doc state a fact without a source link?
6. **Config health**: `python3 scripts/verify_agents.py` passes; roster, agent-brains and CLAUDE.md agree.

## Fix the system, not the symptom
| Symptom | Likely fix |
|---|---|
| Agent ignores a rule | Move rule into its preloaded skill; shorten competing text |
| Agent answers from memory | Strengthen "read knowledge first" + add the missing note |
| Two agents collide | Re-assign file ownership in roster + agent `You own` list |
| Wrong agent picked | Sharpen `description` (what + when) |

## Applying this in OR Insight
- Record each review as 3–5 bullets in `docs/PLAN.md` under "Retro".
- Model changes (e.g. haiku → sonnet for deploy) need evidence: two or more failures on the same task type.
