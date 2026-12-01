# 02 — Pyodide: loading packages (nltk yes, spaCy no)

Sources:
- https://pyodide.org/en/stable/usage/loading-packages.html
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- https://pyodide.org/en/stable/usage/api/js-api.html (loadPackage, loadPackagesFromImports)

Retrieved: 2026-12-01 (docs version 314.0.8)

## Package list facts (packages-in-pyodide, v314.0.8)

| Package | In Pyodide 314.0.8? |
|---|---|
| `nltk` | **Yes: 3.9.4** |
| `regex` (an nltk dependency) | Yes: 2026.3.32 |
| `numpy` | Yes: 2.4.6 |
| `spacy`, `thinc`, `blis`, `cymem`, `preshed`, `srsly` | **No, none of them listed** |

Intro quote: "This is the list of Python packages included with the current version of Pyodide. These packages can be
loaded with `pyodide.loadPackage()` or `micropip.install()`. ... Pure Python packages with wheels on PyPI can be loaded
directly from PyPI with `micropip.install()`."

## Two ways to load

"Only the Python standard library is available after importing Pyodide." Load others with either:

1. **`micropip.install()`** (Python): "for pure Python packages with wheels as well as Pyodide packages (including
   Emscripten/wasm32 binary wheels). It can install packages from PyPI, the JsDelivr CDN or from other URLs."
2. **`pyodide.loadPackage()`** (JS): "for packages built with Pyodide. This is a function with less overhead but also
   more limited functionality."

The docs advise micropip in general, but loadPackage is appropriate "when you are optimizing for size, do not want
to install the `micropip` package, and do not need to install packages from PyPI with dependency resolution."
That is our case.

### `pyodide.loadPackage(names, options)` → `Promise<PackageData[]>`

- `names`: string | string[] | PyProxy. "Either a single package name or URL or a list of them." URLs must be
  wheels: pure-Python `...none-any.whl` or `...cp<pyver>_emscripten_<em_ver>_wasm32.whl`.
- options: `messageCallback` (progress), `errorCallback` (errors/warnings), `checkIntegrity` (default `true`).
- "When you request a package from the official repository, all of the package's dependencies are also loaded.
  There is no dependency resolution when loading packages from custom URLs."
- "In general, loading a package twice is not permitted."

```js
await pyodide.loadPackage("nltk", { messageCallback: (m) => postMessage({ type: "progress", msg: m }) });
await pyodide.loadPackage(["cycler", "pytz"]);   // several at once
```

### `pyodide.loadPackagesFromImports(code, options)`

"Inspect a Python code chunk and use `pyodide.loadPackage()` to install any known packages that the code chunk
imports." Quote: "At present, `loadPackagesFromImports()` will not download packages from PyPI, it will only download
packages included in the Pyodide distribution."

### micropip

```js
await pyodide.loadPackage("micropip");
const micropip = pyodide.pyimport("micropip");
await micropip.install("snowballstemmer");
```

- Supports "pure Python wheels from PyPI" and "pure Python and binary wasm32/emscripten wheels ... from the
  JsDelivr CDN and custom URLs".
- It **cannot** compile C/Cython extensions. A package with native code installs only if a wasm32/emscripten
  wheel exists. This is why spaCy and its compiled deps are unavailable.
- Wheels from other origins need CORS headers.
- micropip checks downloaded wheels against PyPI hash digests. Use `deps=False` to skip dependency resolution.

## Gotchas

- `import nltk` fails with ModuleNotFoundError unless nltk was loaded first (`loadPackage`, the `packages:` option of
  `loadPyodide`, or `loadPackagesFromImports`).
- Loading nltk does not give you NLTK **data** (punkt_tab, stopwords, vader_lexicon). We ship that ourselves (see 04).
- Version drift: Pyodide's nltk (3.9.4) can lag PyPI. The build pins `nltk==3.9.4` so batch and live results agree.
  If Pyodide is upgraded, re-check the list and move both together.
- The packages list is per Pyodide version. Read the page for the exact version you pin
  (`https://pyodide.org/en/314.0.8/usage/packages-in-pyodide.html`).
- Package downloads come from the same CDN folder as `indexURL`. Offline/self-hosting means also hosting the wheels.

## Applying this in OR Insight

- Use `pyodide.loadPackage("nltk")` (no micropip needed); it pulls `regex` and other dependencies automatically.
- Forward `messageCallback` text to the UI's loading status so the live region (07) can say "Loading NLTK…".
- Do not try to `micropip.install("spacy")`. spaCy stays build-time only (the spaCy expert's domain); the browser
  uses the exported gazetteer JSON instead.
- Keep `requirements.txt` `nltk==3.9.4` (owned by the deploy engineer) matched to the Pyodide nltk version.
  Flag any mismatch to the deploy engineer and the NLTK expert.
