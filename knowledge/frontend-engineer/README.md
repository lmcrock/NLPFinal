# Frontend engineer knowledge base — OR Insight

Reference notes for building the OR Insight static front end: a dashboard reading build-time JSON, plus a live
"analyze a comment" box that runs NLTK in the browser via Pyodide inside a Web Worker. Start with
`/docs/04-netlify-architecture.md`.

Retrieved: 2026-12-01. **Pinned Pyodide stable at retrieval: `314.0.8`**
(CDN: `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs`). nltk in that release: **3.9.4**. spaCy: **absent**.

## Read order

| # | File | What it covers |
|---|---|---|
| 1 | [01-pyodide-getting-started.md](01-pyodide-getting-started.md) | CDN pinning, `loadPyodide` options, `runPython` vs `runPythonAsync`, globals, PyProxy/`toJs`/`destroy` |
| 2 | [02-pyodide-packages.md](02-pyodide-packages.md) | `loadPackage`, `loadPackagesFromImports`, micropip limits; nltk 3.9.4 present, spaCy absent |
| 3 | [03-pyodide-webworker.md](03-pyodide-webworker.md) | Official worker pattern. **A module worker is required; `importScripts` is unsupported in 314.x** |
| 4 | [04-pyodide-filesystem.md](04-pyodide-filesystem.md) | `pyodide.FS`, `unpackArchive(buffer, "zip", {extractDir})`, MEMFS, `pyfetch` |
| 5 | [05-web-workers-mdn.md](05-web-workers-mdn.md) | `new Worker` options, `postMessage`, structured clone, `terminate`, `onerror` |
| 6 | [06-fetch-and-static-json.md](06-fetch-and-static-json.md) | `fetch` + `response.ok`, `json()`/`arrayBuffer()`, abort, `cache` modes |
| 7 | [07-accessibility-basics.md](07-accessibility-basics.md) | WCAG 2.2 AA points for dashboards, `aria-live`/`role="status"` for async results |

## Action items surfaced by this research

1. **`docs/04-netlify-architecture.md` §3 worker sketch is outdated.** It uses `importScripts(".../pyodide.js")`,
   but the Pyodide 314.x docs say: "Pyodide requires a module-type worker ... Classic workers using
   `importScripts()` are not supported." Use `new Worker("/worker.js", {type: "module"})` plus
   `import { loadPyodide } from ".../v314.0.8/full/pyodide.mjs"`.
2. Pyodide versioning changed from `0.29.x` to `314.0.x`. Replace "vX.Y.Z" with `v314.0.8` (re-check before release).
3. Return a JSON string from Python (`json.dumps`) to avoid PyProxy/`dict` conversion ambiguity (see 01, Gotchas).

## Ownership / cross-references

- **NLTK expert** writes the Python logic, `site/py/live_analyzer.py` (the `analyze(text)` function, the
  `nltk.data.path` setup, use of `or_lexicon.json` / `or_gazetteer.json`). The frontend only loads, calls and
  renders it. Agree on: the function name, the input (string), the output (JSON string schema).
- **Deploy engineer** owns `netlify.toml` (build command that produces `site/nltk_data.zip` and `site/data/*.json`,
  `Cache-Control` headers, MIME types) and `requirements.txt` (`nltk==3.9.4` must match Pyodide's nltk).
- **spaCy expert** produces build-time outputs only (entities, displaCy HTML, gazetteer export). There is no spaCy in
  the browser.
- **Viz specialist**: chart palette and contrast (see 07).

## Sources (all read 2026-12-01)

- https://pyodide.org/en/stable/usage/quickstart.html
- https://pyodide.org/en/stable/usage/api/js-api.html
- https://pyodide.org/en/stable/usage/type-conversions.html
- https://pyodide.org/en/stable/usage/loading-packages.html
- https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- https://pyodide.org/en/stable/usage/webworker.html
- https://pyodide.org/en/stable/usage/file-system.html
- https://pyodide.org/en/stable/usage/api/python-api/http.html
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers
- https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker
- https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch
- https://developer.mozilla.org/en-US/docs/Web/API/RequestInit
- https://www.w3.org/WAI/WCAG22/quickref/
- https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Guides/Live_regions

## Unverified / open items

- Default Python `dict` → JS conversion in `toJs()` on 314.0.8: the docs contradict each other (Object vs Map).
  Pass `dict_converter` explicitly or return JSON strings.
- Whether `unpackArchive` is synchronous: the signature shows no Promise return, but this wasn't tested.
- `messageerror` event and the worker-side `close()`: they exist in the Worker API but weren't on the MDN page read.
- WCAG 1.4.3 large-text 3:1 exception: standard, but the exception list was truncated in the retrieved extract.
- NLTK data on-disk layout (zipped vs unzipped resources): confirm with the NLTK expert.
- Note: direct fetch of pyodide.org was DNS-blocked in this session; pages were read via the Firecrawl scraper
  (cached copies dated 2026-11-29/30, all showing version 314.0.8).
