# 07 — Pinning Python dependencies (pip, version specifiers, spaCy models)

Sources:
- https://pip.pypa.io/en/stable/reference/requirements-file-format/ (pip v26.3 docs)
- https://pip.pypa.io/en/stable/topics/secure-installs/
- https://packaging.python.org/en/latest/specifications/version-specifiers/
- https://spacy.io/usage/models (section "Downloading and requiring package dependencies")
- https://spacy.io/models (package naming and versioning)
- https://docs.netlify.com/build/configure-builds/manage-dependencies.md (Netlify runs `pip install` on requirements.txt)

Retrieved: 2026-12-01

## requirements.txt format (pip)
- "Each line of the requirements file indicates something to be installed, or arguments to pip install." Forms: `[[--option]...]`, `<requirement specifier>`, `<archive url/path>`, `[-e] <local project path>`, `[-e] <vcs project url>`.
- Encoding UTF-8 by default. Line ending in `\` continues the line. `#` at line start, or whitespace + `#`, starts a comment; "Comments are stripped after line continuations are processed."
- Global options (own line): `-i/--index-url`, `--extra-index-url`, `--no-index`, `-c`, `-r`, `-e`, `-f/--find-links`, `--no-binary`, `--only-binary`, `--prefer-binary`, `--require-hashes`, `--pre`, `--trusted-host`, ...
- Per-requirement options: `--config-settings`, `--hash`.
- Env vars: only `${VAR}` form ("no support for other variable expansion syntaxes such as `$VARIABLE`").
- Example lines from pip docs:
```
docopt == 0.6.1
requests [security] >= 2.8.1, == 2.8.* ; python_version < "2.7"
urllib3 @ https://github.com/urllib3/urllib3/archive/refs/tags/1.26.8.zip
-r other-requirements.txt
-c constraints.txt
```

## Version specifiers (PyPA spec)
| Op | Meaning |
|---|---|
| `~=` | compatible release |
| `==` | version matching (supports `.*` prefix match) |
| `!=` | exclusion |
| `<=`, `>=` | inclusive ordered |
| `<`, `>` | exclusive ordered |
| `===` | arbitrary equality |
- Compatible release equivalences: "`~= 2.2` ... `>= 2.2, == 2.*`" and "`~= 1.4.5` ... `>= 1.4.5, == 1.4.*`".
- `~=` "MUST NOT be used with a single segment version number such as `~=1`."
- Prefix match: trailing `.*` in `==`, e.g. `spacy==3.8.*` matches any 3.8.x.
- Pre-releases "are implicitly excluded from all version specifiers" unless installed already, explicitly requested, or the only match.

## Hash-checking mode (secure installs)
```
FooProject == 1.2 \
  --hash=sha256:2cf24dba...
```
- "Specifying `--hash` against any requirement will activate this mode globally"; or `--require-hashes`.
- Then hashes are required for ALL requirements and ALL transitive dependencies; requirements "must be pinned (either to a URL, filesystem path or using `==`)".
- Generate with `pip hash` / `pip download`. Heavy for spaCy (many deps); optional for this project.

## spaCy models
- Interactive: `python -m spacy download en_core_web_sm`. Exact version: `python -m spacy download en_core_web_sm-3.0.0 --direct`.
- spaCy docs: the `download` command "is mostly intended as a convenient, interactive wrapper ... if you're downloading pipeline packages as part of an automated build process, this only adds an unnecessary layer of complexity. If you know which packages your application needs, you should be specifying them directly."
- Pipeline packages "are valid Python packages, you can add them to your application's `requirements.txt`". Official example:
```
spacy>=3.0.0,<4.0.0
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
```
- URL pattern: `https://github.com/explosion/spacy-models/releases/download/<name>-<ver>/<name>-<ver>-py3-none-any.whl`. `pip install $(spacy info en_core_web_sm --url)` prints/installs the matching URL.
- Versioning: package version `a.b.c` = spaCy major `a`, spaCy minor `b`, model version `c`. So spaCy 3.8.x needs `en_core_web_sm-3.8.*`.
- Load: `spacy.load("en_core_web_sm")`.

## Gotchas
- Model `a.b` must match installed spaCy `a.b`, or spaCy warns/fails. Pin both together.
- The `name @ URL` form is a direct reference; it fetches from github.com at build time (network dependency, but no extra command).
- `pip freeze` output may include local-only packages (e.g. Jupyter); prune before committing.
- Exact `==` pins on every transitive dep make builds reproducible but can block installs on a new Python; pin top-level `==`, transitive via a constraints file if needed.

## Applying this in OR Insight
- Target requirements.txt (verified 2026-12-01: `python -m spacy download en_core_web_sm` with spaCy 3.8.18 installed exactly this wheel, sha256 `1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85`):
```
nltk==3.9.4
spacy==3.8.*
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```
- With the model in requirements.txt, drop `python -m spacy download` from the Netlify build command (Netlify's automatic `pip install` handles it, and it benefits from dependency caching).
- After the first green build, tighten `spacy==3.8.*` to the exact `==3.8.x` shown in the deploy log.
- Keep `nltk==3.9.4` aligned with Pyodide's bundled NLTK so batch and live results agree.
