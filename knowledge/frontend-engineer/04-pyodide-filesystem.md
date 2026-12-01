# 04 — Pyodide virtual filesystem, unpackArchive, pyfetch

Sources:
- https://pyodide.org/en/stable/usage/file-system.html
- https://pyodide.org/en/stable/usage/api/js-api.html (pyodide.FS, unpackArchive, mountNativeFS)
- https://pyodide.org/en/stable/usage/api/python-api/http.html (pyodide.http.pyfetch)

Retrieved: 2026-12-01 (docs version 314.0.8)

## The FS

- "Pyodide includes a file system provided by Emscripten. In JavaScript, the Pyodide file system can be accessed
  through `pyodide.FS` which re-exports the Emscripten File System API." (`pyodide.PATH` = Emscripten Path API.)
- Default is **MEMFS**: "a virtual in-memory file system. The data stored in MEMFS will be lost when the page is
  reloaded." Other Emscripten filesystems: `IDBFS`, `NODEFS`, `PROXYFS`, `WORKERFS`.

```js
pyodide.FS.writeFile("/hello.txt", "hello world!", { encoding: "utf8" });
let s = pyodide.FS.readFile("/hello.txt", { encoding: "utf8" });
pyodide.FS.mkdirTree("/mnt");
pyodide.FS.mount(pyodide.FS.filesystems.IDBFS, {}, "/mnt");   // persistence (needs syncfs)
```

- `pyodide.mountNativeFS(path, fileSystemHandle)` mounts a File System Access API directory handle. The docs call it
  experimental ("only supported in Chromium based browsers"). It's not needed for us.

## `pyodide.unpackArchive(buffer, format, options)`

"Unpack an archive into a target directory."
- `buffer`: `ArrayBuffer | TypedArray`, "The archive as an ArrayBuffer or TypedArray."
- `format`: "one of the formats recognized by `shutil.unpack_archive()`. By default the options are `'bztar'`,
  `'gztar'`, `'tar'`, `'zip'`, and `'wheel'`." Synonyms like `'tar.gz'` and `'tgz'` are accepted.
- `options.extractDir`: "The directory to unpack the archive into. Defaults to the working directory."
- It is synchronous in the docs signature (no Promise return type is listed). Unverified, but treat it as sync.

```js
const resp = await fetch("/nltk_data.zip");
if (!resp.ok) throw new Error(`nltk_data.zip: HTTP ${resp.status}`);
const buf = await resp.arrayBuffer();
pyodide.unpackArchive(buf, "zip", { extractDir: "/" });  // zip's top folder nltk_data/ → /nltk_data
pyodide.runPython(`import nltk; nltk.data.path.append("/nltk_data")`);
```

Sanity check: `pyodide.FS.readdir("/nltk_data")` should list `tokenizers`, `corpora`, `sentiment`.

## Fetching from Python: `pyodide.http`

The docs list these network limits: "No raw socket access", "CORS restrictions", "No synchronous networking in main
thread", "Only HTTP/HTTPS protocols are available". This is why `nltk.download()` won't work in the browser.

`async pyodide.http.pyfetch(request, /, *, signal=None, fetcher=None, **kwargs)` → `FetchResponse`. kwargs pass
through as fetch options.

FetchResponse: `.ok`, `.status`, `.status_text`, `.headers`, `.url`, `.redirected`, `.type`, `.body_used`,
`raise_for_status()` (raises `HttpStatusError` on 4xx/5xx), async `json()`, `text()`, `bytes()`, `memoryview()`,
`buffer()`, `clone()`, `abort()`, and:

- `async unpack_archive(*, extract_dir=None, format=None)`: "Treat the data as an archive and unpack it into target
  directory." Formats: `"zip"`, `"tar"`, `"gztar"`, `"bztar"`. If `format` is omitted, it guesses from the file
  extension.

```python
from pyodide.http import pyfetch
r = await pyfetch("/nltk_data.zip"); r.raise_for_status()
await r.unpack_archive(extract_dir="/")
```

Also `pyodide.http.pyxhr` (sync, requests-like) and `open_url(url)` (sync, "download of binary files is not
supported").

## Gotchas

- `fetch()` does **not** reject on 404. Check `resp.ok` before unpacking, or you will unpack an HTML 404 page and get
  a confusing zip error.
- Check the zip layout: if it was built with `cd site && zip -r nltk_data.zip nltk_data`, it contains `nltk_data/...`,
  so `extractDir: "/"` gives `/nltk_data`. If it was built from inside the folder, the paths differ.
- MEMFS is per worker instance. A reload re-downloads (the HTTP cache helps, see 06).
- punkt_tab, stopwords and vader_lexicon must sit at the paths `nltk.data.find` expects. *(Unverified here, since
  NLTK docs were not read for this note: the downloader stores some resources as `.zip` files, e.g. under
  `sentiment/`, and NLTK can read them in place.)* Let the NLTK expert confirm the layout.
- Relative URLs inside a worker resolve against the **worker script URL**, not the page. Use root-absolute paths
  (`/nltk_data.zip`).

## Applying this in OR Insight

- Fetch `/nltk_data.zip` with JS `fetch` + `arrayBuffer()` + `pyodide.unpackArchive(buf, "zip", {extractDir: "/"})`.
  It's simplest and keeps the error handling in one place (JS). `pyfetch(...).unpack_archive` is an equally valid
  Python-side alternative.
- After unpacking, run `nltk.data.path.append("/nltk_data")` before any tokenizer, stopwords or VADER call.
  Coordinate with the NLTK expert (`live_analyzer.py`) on who does this.
- Small JSON (`/data/or_lexicon.json`, `/data/or_gazetteer.json`) can go in as strings via `globals.set`, or be
  written to the FS with `pyodide.FS.writeFile("/data/or_lexicon.json", text)` and read by Python normally.
- Same-origin Netlify URLs mean no CORS config. The deploy engineer owns `netlify.toml` headers for caching the zip.
