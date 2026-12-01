# 02 — Netlify build environment: Python, Node, dependencies, cache

Sources:
- https://docs.netlify.com/build/configure-builds/available-software-at-build-time.md
- https://docs.netlify.com/build/configure-builds/manage-dependencies.md
- https://docs.netlify.com/build/configure-builds/environment-variables.md
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md (build cache section)

Retrieved: 2026-12-01

## Build image
- "Our current build is based on Ubuntu version 24.04 (also called Noble Numbat)".
- The build "starts a virtual machine to build your site"; before the build command it installs declared dependencies; "Any executables from these dependencies will be made available from the PATH for the remainder of the build."
- The build image in use is shown at Project configuration > Developer settings > Continuous deployment > Build image selection; all software versions appear in the deploy log.

## Languages (table from available-software page)
| Language | Default | Available | Set via |
|---|---|---|---|
| Python | `3.x` | "Any official Python version" | `PYTHON_VERSION` env var, `Pipfile`, or `runtime.txt` |
| Node.js | `24` | "Any version that `nvm` can install" | precedence: `.nvmrc`, `.node-version`, `NODE_VERSION`, UI |
| Go | `1.x` | any official | `GO_VERSION` |
Tools: pip "Corresponds with the installed Python version"; Pipenv same, "Defaults to `latest`"; GNU Make 4.3; Deno 1.x; Hugo; npm/pnpm/Yarn/Bun.
- `zip`/`unzip` are NOT listed on the page (unverified whether present). `python -m zipfile` always works.

## Choosing the Python version
- Options: `PYTHON_VERSION` env var; `runtime.txt` in base dir ("must include the version number only: `x.y`, with no trailing newline"); `Pipfile` via Pipenv.
- "If the site's base directory includes both a `runtime.txt` file and a `Pipfile`, Netlify will use the version specified in `runtime.txt`."
- Docs do not state precedence between `PYTHON_VERSION` and `runtime.txt` (unverified). Use only one mechanism.
- "The list of supported versions depends on the site's selected build image."

## Installing Python dependencies
- pip: generate with `pip freeze > requirements.txt`; "Netlify will use [it] to install your dependencies by running `pip install`." Format: pip requirements-file format (see 07-python-pinning.md).
- Pipenv: commit `Pipfile` (+ `Pipfile.lock` for exact versions); Netlify runs `pipenv install`.
- "If the site's base directory includes both a `requirements.txt` file and a `Pipfile`, Netlify will run `pip install` ... in `requirements.txt`, and ignore the dependencies in the `Pipfile`."
- Files must be in the base directory (repo root by default). The exact pip command-line flags Netlify uses are not documented.

## Node.js
- Default from build image; "We pin the site to that version so your builds won't change even if the build image's defaults change."
- `NODE_VERSION` accepts any nvm string, e.g. `24`.
- If no `package.json` exists, no npm install happens (dependency files are only acted on when present).

## Dependency (build) cache
- "After the initial build, we'll cache the dependencies so we don't have to install them every time you push an update."
- Changing requirements re-runs install, but "It isn't guaranteed a change will take place if the previous dependencies still satisfy the installer".
- Cached directories: search `$NETLIFY_CACHE_DIR` in the image's `run-build-functions.sh`.
- Cache keys: production loads production cache; branch deploys / Deploy Previews load their own cache, falling back to the production cache.
- "If a build fails, it's worth retrying with a cleared build cache" (Retry > "Retry without cache" / clear cache).
- Files your build command writes (e.g. NLTK data, downloaded spaCy model outside site-packages) are NOT documented as cached; assume they are re-downloaded each build.

## Useful build env vars
- `CI=true` by default; some tools treat warnings as errors under CI. Override with `CI='' <command>`; "setting `CI=false` may not work as expected".
- `CONTEXT`, `COMMIT_REF`, `BRANCH`, `DEPLOY_PRIME_URL` are read-only and can be stamped into build output.

## Gotchas
- `runtime.txt` with a trailing newline or `3.12.1` instead of `x.y` may break version detection.
- "Any official Python version" does not mean every wheel exists: spaCy's compiled deps need wheels for the chosen Python; pick a version with published wheels.
- File system is case sensitive (Linux), unlike macOS/Windows dev machines.
- Match local Python version to `PYTHON_VERSION` to reproduce failures.

## Applying this in OR Insight
- Set `PYTHON_VERSION = "3.12"` in `[build.environment]`; do not also add `runtime.txt` or `Pipfile`.
- Put `requirements.txt` at repo root; Netlify runs `pip install` automatically before the build command, so do not repeat `pip install -r` in `command` unless debugging.
- Print versions at the start of the build (`python --version && pip freeze | grep -iE 'spacy|nltk'`) for the deploy log.
- Use `python -m zipfile -c site/nltk_data.zip site/nltk_data` instead of relying on `zip`.
- No `package.json` needed; Node is irrelevant unless JS tooling is added.
