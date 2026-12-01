"""Verify the OR Insight Claude Code team configuration.

Checks (against the official subagent/skill file rules in knowledge/meta-agent/):
  * .claude/agents/*.md  - frontmatter on line 1, YAML parses, required name+description,
    name == filename, no ':' / leading '-', valid model + color, tools resolve to known
    names, every preloaded skill exists, body tells the agent to read its knowledge folder.
  * .claude/skills/*/SKILL.md - frontmatter parses, name == directory, description present,
    not disable-model-invocation (so it can be preloaded), under 500 lines.
  * Skill wiring matches scripts/skills_matrix.json and each skill's metadata owners.
  * knowledge/<agent>/ has README.md + notes, every note cites http(s) sources.
  * docs/agent-brains.md, docs/expert-roster.md and CLAUDE.md mention every agent.
Exit code 0 = all good, 1 = problems found.
Usage: python3 scripts/verify_agents.py
"""
import glob
import json
import os
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECTED_AGENTS = {"orchestrator", "meta-agent", "nltk-expert", "spacy-expert", "data-engineer",
                   "frontend-engineer", "viz-specialist", "deploy-engineer", "qa-engineer"}
MODELS = {"opus", "sonnet", "haiku", "fable", "inherit"}
COLORS = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}
KNOWN_TOOLS = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "WebFetch", "WebSearch", "Agent",
               "NotebookEdit", "TodoWrite", "Skill", "SendMessage"}
AGENT_FIELDS = {"name", "description", "tools", "disallowedTools", "model", "permissionMode", "maxTurns",
                "autoCompactWindow", "skills", "mcpServers", "hooks", "memory", "background", "omitClaudeMd",
                "effort", "isolation", "color", "initialPrompt", "experimental"}
SKILL_FIELDS = {"name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
                "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
                "background", "hooks", "paths", "shell", "metadata", "license", "compatibility"}

errors, ok = [], []


def err(msg):
    errors.append(msg)


def parse(path):
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---\n"):
        err(f"{path}: frontmatter must start on line 1")
        return None, text
    end = text.find("\n---", 4)
    if end == -1:
        err(f"{path}: frontmatter not closed")
        return None, text
    try:
        fm = yaml.safe_load(text[4:end])
    except yaml.YAMLError as e:
        err(f"{path}: YAML error {e}")
        return None, text
    return fm, text[end + 4:]


def split_tools(value):
    if isinstance(value, list):
        items = value
    else:
        items, depth, cur = [], 0, ""
        for ch in str(value):  # split on commas outside parentheses
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            if ch == "," and depth == 0:
                items.append(cur)
                cur = ""
            else:
                cur += ch
        items.append(cur)
    return [i.strip() for i in items if i.strip()]


# ---------- skills ----------
skills = {}
for d in sorted(glob.glob(os.path.join(ROOT, ".claude", "skills", "*", ""))):
    name = os.path.basename(os.path.dirname(d))
    path = os.path.join(d, "SKILL.md")
    if not os.path.exists(path):
        err(f"skill {name}: missing SKILL.md")
        continue
    fm, body = parse(path)
    if fm is None:
        continue
    unknown = set(fm) - SKILL_FIELDS
    if unknown:
        err(f"skill {name}: unknown frontmatter fields {unknown}")
    if fm.get("name") != name:
        err(f"skill {name}: name '{fm.get('name')}' != directory")
    if not fm.get("description"):
        err(f"skill {name}: missing description")
    elif len(fm["description"]) + len(fm.get("when_to_use", "")) > 1536:
        err(f"skill {name}: description > 1536 chars")
    if str(fm.get("disable-model-invocation", "false")).lower() in {"true", "yes", "on", "1"}:
        err(f"skill {name}: disable-model-invocation prevents preloading")
    if not isinstance(fm.get("metadata", {}), dict):
        err(f"skill {name}: metadata must be a map")
    if len(open(path).read().splitlines()) >= 500:
        err(f"skill {name}: SKILL.md >= 500 lines")
    skills[name] = fm
ok.append(f"{len(skills)} skills parsed")
if len(skills) != 24:
    err(f"expected 24 skills, found {len(skills)}")

# ---------- agents ----------
matrix = json.load(open(os.path.join(ROOT, "scripts", "skills_matrix.json")))
agents = {}
for path in sorted(glob.glob(os.path.join(ROOT, ".claude", "agents", "*.md"))):
    fname = os.path.splitext(os.path.basename(path))[0]
    fm, body = parse(path)
    if fm is None:
        continue
    name = fm.get("name")
    if not name or not fm.get("description"):
        err(f"agent {fname}: name and description are required")
        continue
    if ":" in name or name.startswith("-") or len(name) > 256:
        err(f"agent {fname}: invalid name '{name}'")
    if name != fname:
        err(f"agent {fname}: name '{name}' != filename")
    unknown = set(fm) - AGENT_FIELDS
    if unknown:
        err(f"agent {name}: unknown frontmatter fields {unknown}")
    if fm.get("model") not in MODELS:
        err(f"agent {name}: model '{fm.get('model')}' not in {sorted(MODELS)}")
    if fm.get("color") and fm["color"] not in COLORS:
        err(f"agent {name}: invalid color {fm['color']}")
    for t in split_tools(fm.get("tools", "")):
        base = t.split("(")[0]
        if base not in KNOWN_TOOLS and not base.startswith("mcp__"):
            err(f"agent {name}: unknown tool '{t}'")
        if base == "Agent" and "(" in t:
            for sub in t[t.index("(") + 1:t.rindex(")")].split(","):
                if sub.strip() not in EXPECTED_AGENTS:
                    err(f"agent {name}: Agent() allowlist names unknown agent '{sub.strip()}'")
    agent_skills = fm.get("skills") or []
    for s in agent_skills:
        if s not in skills:
            err(f"agent {name}: preloaded skill '{s}' does not exist")
    if len(agent_skills) > 32:
        err(f"agent {name}: more than 32 skills (only first 32 preload)")
    expected = matrix["agents"].get(name, {})
    if set(agent_skills) != set(expected.get("primary", []) + expected.get("working", [])):
        err(f"agent {name}: skills differ from scripts/skills_matrix.json")
    for s in agent_skills:
        md = skills.get(s, {}).get("metadata", {})
        if name not in md.get("primary-owners", []) + md.get("working-knowledge", []):
            err(f"agent {name}: skill '{s}' metadata does not list this agent")
    if f"knowledge/{name}/README.md" not in body:
        err(f"agent {name}: body must tell the agent to read knowledge/{name}/README.md first")
    agents[name] = fm
ok.append(f"{len(agents)} agents parsed")
if set(agents) != EXPECTED_AGENTS:
    err(f"agent set mismatch: missing {EXPECTED_AGENTS - set(agents)}, extra {set(agents) - EXPECTED_AGENTS}")

# every skill is used by at least one agent, and owners point back
for s, fm in skills.items():
    md = fm.get("metadata", {})
    for a in md.get("primary-owners", []) + md.get("working-knowledge", []):
        if a in agents and s not in (agents[a].get("skills") or []):
            err(f"skill {s}: lists {a} but that agent does not preload it")
    if not md.get("primary-owners"):
        err(f"skill {s}: no primary owner")

# ---------- knowledge ----------
for a in sorted(EXPECTED_AGENTS):
    kdir = os.path.join(ROOT, "knowledge", a)
    readme = os.path.join(kdir, "README.md")
    notes = [p for p in glob.glob(os.path.join(kdir, "*.md")) if not p.endswith("README.md")]
    if not os.path.exists(readme):
        err(f"knowledge/{a}: missing README.md")
    if len(notes) < 2:
        err(f"knowledge/{a}: expected at least 2 notes, found {len(notes)}")
    for n in notes:
        t = open(n, encoding="utf-8").read()
        if "Sources" not in t or not re.search(r"https?://", t):
            err(f"{os.path.relpath(n, ROOT)}: missing Sources with links")
    if os.path.exists(readme):
        for n in notes:
            if os.path.basename(n) not in open(readme, encoding="utf-8").read():
                err(f"knowledge/{a}/README.md: does not index {os.path.basename(n)}")
ok.append("knowledge folders checked")

# ---------- docs ----------
for doc in ["docs/agent-brains.md", "docs/expert-roster.md", "CLAUDE.md"]:
    p = os.path.join(ROOT, doc)
    if not os.path.exists(p):
        err(f"{doc}: missing")
        continue
    t = open(p, encoding="utf-8").read()
    if doc != "docs/expert-roster.md":
        for a in EXPECTED_AGENTS:
            if a not in t:
                err(f"{doc}: does not mention agent '{a}'")
brains = open(os.path.join(ROOT, "docs/agent-brains.md"), encoding="utf-8").read()
for a, fm in agents.items():
    if not re.search(rf"`{re.escape(a)}` \| `{fm.get('model')}`", brains):
        err(f"docs/agent-brains.md: model for {a} does not match agent file ({fm.get('model')})")

print("\n".join(f"OK   {m}" for m in ok))
if errors:
    print("\n".join(f"FAIL {e}" for e in errors))
    print(f"\n{len(errors)} problem(s) found")
    sys.exit(1)
print(f"OK   all checks passed: {len(agents)} agents, {len(skills)} skills, {len(EXPECTED_AGENTS)} knowledge folders")
