---
name: static-web-frontend
description: "Building the OR Insight static site with plain HTML, CSS and vanilla JS (no framework, no backend). Use when creating pages, layout, filters, or loading site/data JSON."
metadata:
  primary-owners: ["frontend-engineer", "viz-specialist"]
  working-knowledge: ["qa-engineer"]
---

# Static HTML/CSS/vanilla JS

**Primary owner(s):** frontend-engineer, viz-specialist · **Also used by:** qa-engineer

## Rules
- Files: `site/index.html`, `site/app.js` (ES module), `site/styles.css`, `site/worker.js`, `site/about.html`. No build step for JS; no framework.
- Load data with `fetch('/data/<file>.json')`, handle errors with a visible message; never block render on Pyodide.
- Sections: overview KPIs, entities table, manufacturers, issues & collocations, comment explorer (source filter, synthetic badge), live analyzer, evaluation, About/disclaimer.
- CSS custom properties for colors (light/dark via `prefers-color-scheme`), system font stack, mobile-first, 16px side gutters, no horizontal scroll at 320px.
- External scripts only from pinned CDN URLs (Pyodide, Chart.js). Escape any text inserted into the DOM (`textContent`), except our own displaCy HTML fragments.

## References
`docs/04-netlify-architecture.md` §5–6, `knowledge/frontend-engineer/05-06*.md`.
