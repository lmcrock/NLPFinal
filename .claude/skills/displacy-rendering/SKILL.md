---
name: displacy-rendering
description: "Pre-rendering spaCy displaCy entity/dependency visuals to static HTML at build time and embedding them in the Netlify site. Use when generating data/displacy/*.html or showing them in the UI."
metadata:
  primary-owners: ["spacy-expert"]
  working-knowledge: ["frontend-engineer", "viz-specialist"]
---

# displaCy static rendering

**Primary owner(s):** spacy-expert · **Also used by:** frontend-engineer, viz-specialist

## Rules
- Render at build time only: `displacy.render(doc, style="ent", page=False, options={"ents": [...], "colors": {...}})` → write `site/data/displacy/<id>.html`. `style="dep"` with `options={"compact": True}` for short sentences only.
- Colors for custom labels are defined once (shared with the Viz palette, skill `data-visualization`).
- Dep SVGs get a random id per render, so builds are not byte-identical; `ent` output is deterministic. Prefer `ent` for snapshots/tests.
- Pick 6–10 showcase comments (mix of sources, entity types, negation) deterministically by id.
- Frontend inserts the HTML from our own origin into a container (no third-party HTML); wrap in a scrollable box for phone width.
- Never claim spaCy runs live in the browser; label these panels "pre-computed with spaCy at build time".

## References
`docs/02-spacy.md` §6, `knowledge/spacy-expert/07-displacy.md`, `knowledge/viz-specialist/06-displacy-embedding.md`.
