---
name: netlify-build-config
description: "Configuring OR Insight's Netlify deploy: netlify.toml build command, publish dir, PYTHON_VERSION, headers, Deploy Previews and the Netlify CLI. Use when editing netlify.toml, debugging builds, or deploying."
metadata:
  primary-owners: ["deploy-engineer"]
  working-knowledge: ["orchestrator", "frontend-engineer", "qa-engineer"]
---

# Netlify build configuration

**Primary owner(s):** deploy-engineer · **Also used by:** orchestrator, frontend-engineer, qa-engineer

## Rules
- `netlify.toml` at repo root: `[build] publish = "site"`, `command` = NLTK data download to `site/nltk_data` → `python -m zipfile -c nltk_data.zip nltk_data` (in `site/`; `zip` is not in the build image list) → `python pipeline/build_site_data.py`.
- `[build.environment] PYTHON_VERSION = "3.12"`; dependencies from root `requirements.txt`, which Netlify pip-installs before the build command. The spaCy model is a pinned wheel URL in `requirements.txt` (spaCy's recommendation for automated builds), not `spacy download`.
- Netlify Functions support JS/TS and Go only — **no Python at request time**. No Functions needed for the MVP.
- Build must finish well under the 15-min default limit (community-reported); target < 5 min; no openFDA calls during build.
- Headers: `Cache-Control` short for `/data/*`, long + immutable only for versioned assets.
- After `nltk.downloader`, assert data exists with `nltk.data.find(...)` (the downloader does not fail the build on errors).
- Verify with `netlify build` locally when possible, then Deploy Preview; production deploy only from `main`.

## References
`docs/04-netlify-architecture.md`, `knowledge/deploy-engineer/`.
