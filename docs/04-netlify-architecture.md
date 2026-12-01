# 04 — Netlify: What It Can and Cannot Run, and the Recommended Architecture

> Hard requirement: **OR Insight must be deployed on Netlify.**
> Research date: 2026-11-30. Netlify facts are from current docs.netlify.com pages unless marked *(community forum)*.

## TL;DR

| Question | Answer |
|---|---|
| Can Netlify run **Python at build time**? | **Yes.** The build image (Ubuntu 24.04) has Python 3.x. Set the version with `PYTHON_VERSION` (or `runtime.txt` / `Pipfile`). `requirements.txt` is installed with pip. NLTK + spaCy + `en_core_web_sm` can run in the build. |
| Can Netlify **Functions** run Python? | **No.** Functions are **JavaScript/TypeScript (Node)** and **Go**. Edge Functions are **TypeScript/JavaScript on Deno**. Netlify's docs do not mention Python functions anywhere. |
| Can we run a Flask / FastAPI / Streamlit server on Netlify? | **No.** Netlify serves static files and serverless functions; there is no long-running Python process. |
| Can **Pyodide** (Python in the browser via WebAssembly) run NLTK? | **Yes.** NLTK **3.9.4** is prebuilt in the current Pyodide distribution. Data files (punkt_tab, stopwords, vader_lexicon) must be served by us. |
| Can Pyodide run **spaCy**? | **No (not officially).** spaCy is **not** in Pyodide's package list, nor are its compiled dependencies (`thinc`, `blis`, `cymem`, `preshed`, `murmurhash`, `srsly`). `micropip` can't install them because they are C/Cython extensions without wasm wheels. Community experiments (e.g. "spacy-wasm") exist but are not production-ready. |

### ✅ Recommendation: "Build-time NLP + static site + in-browser NLTK"

1. **Netlify build (Python):** run the **full NLTK + spaCy pipeline** over the whole dataset and write the results as static JSON (plus pre-rendered displaCy HTML).
2. **Static front-end:** a dashboard (HTML/CSS/JS + a charting library) reads those JSON files. This is fast, free-tier friendly and has no cold starts.
3. **Live "Analyze a new comment" box:** **Pyodide in a Web Worker** runs **NLTK** (tokenize, custom stopwords, VADER with the OR lexicon) plus **gazetteer entity tagging** using the patterns that spaCy's EntityRuler uses (exported to JSON at build time, matched with NLTK's `MWETokenizer`).
4. **Optional JS Netlify Function** only for non-NLP utility (e.g. proxying openFDA with a hidden API key during a scheduled data refresh). Not needed for the MVP.

This uses **both NLTK and spaCy in one app**, deploys **100% on Netlify**, and is honest about the limits: full spaCy parsing happens at build time; live typing in the browser gets NLTK plus spaCy-derived entity rules.

---

## 1. What Netlify can run

### 1.1 Build environment (where our Python NLP runs)

From *Available software at build time*:
- Build image: **Ubuntu 24.04 (Noble Numbat)**
- **Python 3.x**, "any official Python version", set by the build environment variable **`PYTHON_VERSION`**, a `Pipfile`, or `runtime.txt`
- pip and Pipenv are available; Netlify installs dependencies from `requirements.txt` with pip
- **Node 24** default (for any JS tooling)

The **build time limit** defaults to **15 minutes**, and support can raise it per site *(community forum; not on a current docs page)*. Our pipeline (a few thousand short texts with `en_core_web_sm`) should take well under 5 minutes. Keep it that way: cache downloaded FDA data in the repo (or a committed snapshot) instead of hitting openFDA on every build.

> Python 3.12 is the safe choice for spaCy 3.8 wheels. Set `PYTHON_VERSION = "3.12"`. Newer Python versions may lack prebuilt wheels for spaCy's compiled dependencies, which would force a slow or failing source build.

### 1.2 Netlify Functions (serverless, request-time)

From *Functions configuration*, *API* and *Background functions* docs:

| Property | Value |
|---|---|
| Languages | **TypeScript / JavaScript (Node.js)** and **Go**. *Not Python.* |
| Default directory | `netlify/functions` |
| Synchronous execution limit | **60 s** default |
| Memory | **1024 MB** default, configurable **1024–4096 MB** |
| Buffered request/response payload | **6 MB** (binary effectively ~4.5 MB after base64) |
| Streamed response | **20 MB**, 60 s |
| Background functions | Up to **15 min**, 256 KB payload |
| Edge Functions | TypeScript/JavaScript on **Deno**, at the edge |

**Implication:** a function could call an *external* Python NLP API, but then the NLP isn't really running on Netlify. We **reject** that for this project (see §4).

### 1.3 Static hosting

Everything in the publish directory is served from Netlify's CDN, including JSON data files, NLTK data zips for Pyodide, and pre-rendered displaCy HTML.

## 2. What Netlify cannot run

- No Python Functions, no Python at request time on Netlify servers.
- No persistent servers: no Flask/Django/FastAPI/Streamlit/Gradio.
- No spaCy in the browser (Pyodide lacks spaCy and its compiled dependencies).
- Build-time work has a time limit (15 min default *(community forum)*). Very large models (`en_core_web_lg`, transformers) and huge datasets are a bad fit.

## 3. Pyodide (Python in the browser), details for the live analyzer

- The current stable Pyodide package list includes **`nltk` 3.9.4**. It loads with `await pyodide.loadPackage("nltk")`. No spaCy.
- **NLTK data cannot be fetched with `nltk.download()` in the browser** (it relies on sockets/urllib). Instead:
  1. At build time: `python -m nltk.downloader -d site/nltk_data punkt_tab stopwords vader_lexicon`
  2. Optionally zip them (`site/nltk_data.zip`) to make one request.
  3. In the worker: `fetch()` the zip, write it into Pyodide's virtual FS (`pyodide.unpackArchive(buffer, "zip", {extractDir: "/"})`; the archive's top folder is `nltk_data/`), then in Python `nltk.data.path.append("/nltk_data")`.
  - Serving from **our own Netlify origin** avoids CORS issues.
- Load Pyodide from the jsDelivr CDN with a **pinned version** (`https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` as of 2026-12-01). The team must pin the exact version listed on the Pyodide site at build time and **not** use "latest".
- Run Pyodide in a **Web Worker** so the page stays responsive. The first load downloads the Python runtime plus NLTK (several MB, a few seconds). Show a "Loading Python NLP engine…" state, then cache.
- Ship the **same** `or_lexicon.json`, stopword policy and `or_gazetteer.json` used at build time, so live and batch results agree.

> **Update 2026-12-01 (from `knowledge/frontend-engineer/03-pyodide-webworker.md`):** current Pyodide (**314.0.8**) requires a **module worker**: "Pyodide requires a module-type worker because `pyodide.asm.mjs` is an ES module. Classic workers using `importScripts()` are not supported." The sketch below uses the module form.

```js
// main thread: const worker = new Worker("/worker.js", { type: "module" });
// worker.js (module worker sketch)
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs"; // pinned
let py;
async function init() {
  py = await loadPyodide();
  await py.loadPackage("nltk");
  const buf = await (await fetch("/nltk_data.zip")).arrayBuffer();
  py.unpackArchive(buf, "zip", { extractDir: "/" });   // zip contains nltk_data/… → /nltk_data
  const lex = await (await fetch("/data/or_lexicon.json")).text();
  const gaz = await (await fetch("/data/or_gazetteer.json")).text();
  py.globals.set("LEX_JSON", lex); py.globals.set("GAZ_JSON", gaz);
  await py.runPythonAsync(await (await fetch("/py/live_analyzer.py")).text());
}
self.onmessage = async (e) => {
  if (!py) await init();
  py.globals.set("INPUT_TEXT", e.data.text);
  const out = await py.runPythonAsync("analyze(INPUT_TEXT)");  // returns JSON string
  self.postMessage(JSON.parse(out));
};
```

## 4. Architectures considered

| Option | Verdict | Why |
|---|---|---|
| **A. Build-time Python (NLTK+spaCy) → static JSON + Pyodide NLTK live box** | ✅ **Recommended** | Runs entirely on Netlify; uses both libraries for real; fast; free tier; reproducible |
| B. Build-time only (no live box) | Fallback | Simplest; but no interactivity for the demo |
| C. Pyodide only (everything in browser) | ❌ | spaCy unavailable in Pyodide, so the spaCy requirement fails |
| D. Netlify Function (JS) → external Python API (Render/Fly/HF Spaces) | ❌ for this project | NLP isn't running on Netlify; second host, cold starts, secrets |
| E. Rewrite NLP in JS (compromise.js, wink-nlp) inside a Netlify Function | ❌ | Doesn't use NLTK or spaCy |
| F. Go Netlify Function | ❌ | No NLTK/spaCy in Go |

## 5. Proposed repository layout

```
/
├── netlify.toml
├── requirements.txt            # nltk, spacy, (requests for data pulls)
├── pipeline/                   # Python, runs at Netlify build
│   ├── ingest_maude.py         # (run locally / by maintainers; commits snapshot to data/raw)
│   ├── make_synthetic.py       # seeded generator → data/synthetic/feedback.jsonl
│   ├── build_patterns.py       # gazetteer → or_patterns.jsonl + or_gazetteer.json
│   ├── nltk_stage.py           # tokenize, stopwords, VADER, FreqDist, collocations
│   ├── spacy_stage.py          # ruler, NER, noun chunks, lemmas, dep aspect pairs, displaCy
│   └── build_site_data.py      # orchestrates → site/data/*.json
├── data/
│   ├── raw/maude_snapshot.jsonl
│   ├── synthetic/feedback.jsonl
│   ├── patterns/or_patterns.jsonl
│   ├── lexicon/or_lexicon.json
│   └── gold/gold_labels.jsonl
├── site/                       # publish dir
│   ├── index.html  app.js  styles.css
│   ├── worker.js   py/live_analyzer.py
│   ├── data/            # generated at build (gitignored)
│   └── nltk_data.zip    # generated at build (gitignored)
├── tests/                      # pytest: tokenizer edge cases, ruler patterns, lexicon
└── docs/
```

### `netlify.toml` (starting point)

```toml
[build]
  command = """
    python -m nltk.downloader -d site/nltk_data punkt_tab stopwords vader_lexicon &&
    python -c "import nltk; nltk.data.path.insert(0,'site/nltk_data'); [nltk.data.find(r) for r in ('tokenizers/punkt_tab','corpora/stopwords','sentiment/vader_lexicon.zip')]" &&
    (cd site && python -m zipfile -c nltk_data.zip nltk_data) &&
    python pipeline/build_site_data.py
  """
  publish = "site"

[build.environment]
  PYTHON_VERSION = "3.12"

[[headers]]
  for = "/data/*"
  [headers.values]
    Cache-Control = "public, max-age=300"
```

`requirements.txt` (pin exact versions after the first green build):

```
nltk==3.9.4      # match the NLTK version prebuilt in Pyodide so batch and live results agree
spacy==3.8.*
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
```

(As of this research PyPI already has NLTK 3.10.x, but Pyodide ships 3.9.4. Pin the build to the Pyodide version, or re-check the Pyodide package list and move both together.)

Notes:
- The `nltk.data.find` line is there because the NLTK command-line downloader does not exit with an error when a download fails (`knowledge/nltk-expert/06-data-downloads.md`). Without it, a build could pass with data missing.
- The model is installed from its pinned wheel URL in `requirements.txt` (spaCy's docs recommend this over `spacy download` for automated builds; URL verified 2026-12-01).
- `zip` is not listed in Netlify's build software, so the command uses `python -m zipfile -c`, which always works.
- Test locally with the Netlify CLI (`netlify build`, then `netlify dev` or `netlify deploy --dir=site`).
- Don't call openFDA during every Netlify build: commit a **dated snapshot** (`data/raw/maude_snapshot.jsonl`) produced by `ingest_maude.py`. This keeps builds deterministic and avoids the 1,000/day keyless rate limit.

## 6. Static JSON contract (front-end ↔ pipeline)

| File | Contents |
|---|---|
| `data/summary.json` | counts by source/category/role/service line; overall sentiment distribution |
| `data/entities.json` | per canonical entity: label, mentions, mean compound, pos/neu/neg counts, top issues, top manufacturers |
| `data/manufacturers.json` | per manufacturer: mentions, sentiment, top items, top issues (source-split; "share of reports" wording) |
| `data/terms.json` | FreqDist top terms (all / negative only), ConditionalFreqDist by category |
| `data/collocations.json` | top bigrams/trigrams by likelihood ratio and PMI (negative comments) |
| `data/comments.json` | per comment: text, source, synthetic flag, sentence scores, entities (char offsets), aspect pairs |
| `data/displacy/*.html` | pre-rendered entity/dependency visuals for showcase comments |
| `data/eval.json` | gold-set metrics: VADER stock vs. tuned, ruler P/R/F1 |
| `data/or_lexicon.json`, `data/or_gazetteer.json` | shared with the Pyodide live analyzer |

## Sources

- Netlify, Available software at build time (Ubuntu 24.04, Python via `PYTHON_VERSION`/`runtime.txt`/`Pipfile`, Node 24): https://docs.netlify.com/build/configure-builds/available-software-at-build-time/
- Netlify, Manage dependencies (pip + `requirements.txt`): https://docs.netlify.com/build/configure-builds/manage-dependencies/
- Netlify, Configurable Python versions announcement: https://www.netlify.com/blog/announcing-configurable-python-versions-in-netlify-builds
- Netlify, Functions overview: https://docs.netlify.com/build/functions/overview/
- Netlify, Functions configuration (60 s, 1024–4096 MB, payload limits, Node.js and Go): https://docs.netlify.com/build/functions/configuration/
- Netlify, Functions API (streaming 60 s / 20 MB): https://docs.netlify.com/build/functions/api/
- Netlify, Background functions (15 min): https://docs.netlify.com/build/functions/background-functions/
- Netlify, Edge Functions limits: https://docs.netlify.com/build/edge-functions/limits/
- Netlify Support Forums, build time limit (15 min default, API to raise): https://answers.netlify.com/t/support-guide-how-to-use-the-api-to-increase-your-sites-build-time-limit/52805
- Pyodide, Packages built in Pyodide (nltk 3.9.4 present, spaCy absent): https://pyodide.org/en/stable/usage/packages-in-pyodide.html
- Pyodide, Loading packages / micropip (pure-Python wheels only): https://pyodide.org/en/stable/usage/loading-packages.html
- Pyodide API `unpackArchive`: https://pyodide.org/en/stable/usage/api/js-api.html
