---
name: task-planning
description: "Breaking OR Insight into ordered, owned tasks with clear handoffs following the roster's build phases. Use when planning work, assigning agents, or unblocking dependencies."
metadata:
  primary-owners: ["orchestrator"]
  working-knowledge: ["meta-agent"]
---

# Task planning & sequencing

**Primary owner(s):** orchestrator · **Also used by:** meta-agent

## Phases (critical path)
0. Orchestrator + Meta: plan, agent prompts, JSON contract, repo skeleton.
1. Data ‖ Deploy: dataset + schema ‖ `netlify.toml` + empty site deploys green.
2. spaCy → NLTK: patterns/gazetteer first, then NLTK uses them.
3. Frontend ‖ Viz: dashboard on real JSON ‖ Pyodide live box.
4. QA: tests, gold-set eval → `eval.json`, Deploy Preview smoke test.
5. Orchestrator + Meta: final merge, docs, retro.

## Rules
- Each task: owner, inputs, outputs (files), acceptance check, dependencies. One owner per file.
- Parallelize only tasks with disjoint files; interfaces (JSON contract, `or_patterns.jsonl`, `or_lexicon.json`) are frozen before consumers start.
- Delegate by naming the agent (e.g. "use the spacy-expert agent to …") with a self-contained brief: goal, files, constraints, done-when.
- Track status in `docs/PLAN.md`; re-plan when a phase slips rather than overlapping phases.
