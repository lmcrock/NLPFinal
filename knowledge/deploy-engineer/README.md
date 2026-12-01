# Deploy engineer knowledge base (OR Insight on Netlify)

Retrieved: 2026-12-01. Context: static site, Python runs only at Netlify build time (pip install nltk + spaCy, en_core_web_sm, NLTK data, pipeline writes JSON into `site/`). No Netlify Functions. Architecture: /home/user/NLPFinal/docs/04-netlify-architecture.md.

## Read order
1. `01-netlify-toml.md`: `[build]`, `[build.environment]`, `[context.*]`, `[[headers]]`, `[[redirects]]`, `ignore` exit codes.
2. `02-build-environment-python.md`: Ubuntu 24.04 image, `PYTHON_VERSION`/`runtime.txt`/`Pipfile`, automatic `pip install` of requirements.txt, Node 24 default, dependency cache.
3. `07-python-pinning.md`: requirements.txt syntax, `==`/`~=`/`.*`, hashes, spaCy model as direct-URL requirement.
4. `03-build-limits-and-troubleshooting.md`: 15 min build limit (community forum), common failures, retry without cache, rollback.
5. `06-headers-caching.md`: `_headers` vs netlify.toml, Netlify default Cache-Control, invalidation on deploy.
6. `05-deploy-previews-and-cli.md`: Deploy Previews, branch deploys, `netlify build`/`dev`/`deploy --dir --no-build --prod`/`link`.
7. `04-functions-limits.md`: why no Python on request path (Functions = TS/JS/Go; Edge = Deno), limits for reference.

## Key facts at a glance
- Python: default `3.x`, any official version; set `PYTHON_VERSION = "3.12"`.
- `requirements.txt` in base dir → Netlify runs `pip install` before the build command.
- `netlify.toml` overrides UI; headers/redirects are global (not context-scoped).
- Build limit: 15 min default *(community forum, not on a docs page)*.
- Files > 10 MB may fail to upload to the CDN.
- Functions: no Python. 60 s sync, 1024 MB default memory, 6 MB buffered payload, background 15 min.
- `netlify deploy` builds first by default; use `--no-build` for a prebuilt `site/`.

## Sources (all read 2026-12-01)
Netlify docs (fetched as `.md`):
- https://docs.netlify.com/llms.txt
- https://docs.netlify.com/build/configure-builds/file-based-configuration.md
- https://docs.netlify.com/build/configure-builds/ignore-builds.md
- https://docs.netlify.com/build/configure-builds/overview.md
- https://docs.netlify.com/build/configure-builds/environment-variables.md
- https://docs.netlify.com/build/configure-builds/available-software-at-build-time.md
- https://docs.netlify.com/build/configure-builds/manage-dependencies.md
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md
- https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview.md
- https://docs.netlify.com/deploy/deploy-types/deploy-previews.md
- https://docs.netlify.com/deploy/deploy-types/branch-deploys.md
- https://docs.netlify.com/build/functions/configuration.md
- https://docs.netlify.com/build/functions/api.md
- https://docs.netlify.com/build/functions/background-functions.md
- https://docs.netlify.com/build/functions/overview.md
- https://docs.netlify.com/build/edge-functions/overview.md
- https://docs.netlify.com/build/edge-functions/limits.md
- https://docs.netlify.com/manage/routing/headers.md
- https://docs.netlify.com/build/caching/caching-overview.md
- https://docs.netlify.com/api-and-cli-guides/cli-guides/get-started-with-cli.md
- https://docs.netlify.com/api-and-cli-guides/cli-guides/local-development.md

Netlify CLI reference:
- https://cli.netlify.com/commands/deploy/
- https://cli.netlify.com/commands/build/
- https://cli.netlify.com/commands/link/

Community forum (search excerpts only, marked where used):
- https://answers.netlify.com/t/build-timeout-and-node-settings/52546
- https://answers.netlify.com/t/extending-build-time/116675
- https://answers.netlify.com/t/increase-build-timeout/113634

Python packaging / spaCy:
- https://pip.pypa.io/en/stable/reference/requirements-file-format/
- https://pip.pypa.io/en/stable/topics/secure-installs/
- https://packaging.python.org/en/latest/specifications/version-specifiers/
- https://spacy.io/usage/models
- https://spacy.io/models

## Open / unverified items
- Build time limit only from community forum.
- Whether `zip` exists in the build image (not listed on available-software page); use `python -m zipfile`.
- Precedence between `PYTHON_VERSION` and `runtime.txt` not documented; use one mechanism.
- Whether directories written by the build command (NLTK data) are cached: not documented; assume no.
- Whether `netlify build` (CLI) runs the automatic pip install locally: not documented.
- ~~Exact `en_core_web_sm` version~~ resolved 2026-12-01: 3.8.0 wheel URL verified (see 07-python-pinning.md).
