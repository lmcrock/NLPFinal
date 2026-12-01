# NLTK Data: download, search path, offline/CI, punkt -> punkt_tab

Sources:
- https://www.nltk.org/data.html
- https://www.nltk.org/api/nltk.downloader.html
- https://www.nltk.org/api/nltk.data.html
- https://www.nltk.org/news.html
- https://www.nltk.org/api/nltk.tokenize.punkt.html

Retrieved: 2026-12-01

## Packages OR Insight needs
| Package id | Used by | Installed at |
|---|---|---|
| `punkt_tab` | `sent_tokenize`, `word_tokenize`, `PunktTokenizer` | `tokenizers/punkt_tab/<lang>/` |
| `stopwords` | `nltk.corpus.stopwords` | `corpora/stopwords/` |
| `vader_lexicon` | `SentimentIntensityAnalyzer` | `sentiment/vader_lexicon.zip` |

(The paths come from the default `lexicon_file` and the local `PunktTokenizer.load_lang` source.)
Collections: "all", "book" (data for the book's examples) and "all-corpora" (data.html).

## Downloading
Python:
```python
import nltk
nltk.download("punkt_tab", download_dir="./nltk_data", quiet=True, raise_on_error=True)
```
`Downloader.download(info_or_id=None, download_dir=None, quiet=False, force=False,
prefix='[nltk_data]', halt_on_error=True, raise_on_error=False, print_error_to=...)` (API page).
The local 3.10.4 build adds `hf=False, extract=None`. Don't rely on these for 3.9.4.
- `quiet=True` suppresses the progress output. `force=True` re-downloads. `raise_on_error=True` raises
  instead of only printing the error (so in CI the failure is loud). `nltk.download(...)` returns a bool (local source).
- `status()` returns "INSTALLED, NOT_INSTALLED, STALE, or PARTIAL". `update(quiet=False, ...)`: "Re-download
  any packages whose status is STALE."

Command line (verbatim usage from the API page):
```
python -m nltk.downloader [-d DATADIR] [-q] [-f] [-k] PACKAGE_IDS
```
data.html: "You can use the `-d` flag to specify a different location (but if you do this, be sure to
set the `NLTK_DATA` environment variable accordingly)." Central install example:
`sudo python -m nltk.downloader -d /usr/local/share/nltk_data all`.
For the local 3.10.4 CLI, `-e/--exit-on-error` stops at the first failure, but the script never calls
`sys.exit(1)`. A build can therefore pass with data missing. Verify afterwards with `nltk.data.find` (below).

Default download dir (API page): on non-Windows systems, "the first of the following which exists or which can be
created with write permission: /usr/share/nltk_data, /usr/local/share/nltk_data, /usr/lib/nltk_data,
/usr/local/lib/nltk_data, ~/nltk_data."

Proxy (data.html): `nltk.set_proxy('http://proxy.example.com:3128', ('USERNAME', 'PASSWORD'))`.
Manual install (data.html): create `nltk_data/{corpora,tokenizers,sentiment,...}`. Then unzip each package from
`https://www.nltk.org/nltk_data/` into its subfolder, e.g. `corpora/brown.zip` goes to `nltk_data/corpora/brown`.
Finally set `NLTK_DATA`.

## Search path: nltk.data.path
- API docs: "A list of directories where the NLTK data package might reside. These directories will be
  checked in order when looking for a resource in the data package. Note that this allows users to
  substitute in their own versions of resources".
- Order in the local source (3.10.4, POSIX):
  1. each entry of `NLTK_DATA` (split on `os.pathsep`, `~` expanded)
  2. `~/nltk_data`
  3. `sys.prefix/nltk_data`, `sys.prefix/share/nltk_data`, `sys.prefix/lib/nltk_data`
  4. `/usr/share/nltk_data`, `/usr/local/share/nltk_data`, `/usr/lib/nltk_data`, `/usr/local/lib/nltk_data`
- `NLTK_DATA` is read **at import time**. In code, change the list directly: `nltk.data.path.insert(0, "./nltk_data")`.
  Do this before the first resource load. `sent_tokenize` caches its tokenizer (lru_cache).

## nltk.data.find
`nltk.data.find(resource_name, paths=None)`: "Find the given resource by searching through the
directories and zip files in paths ... Returns a corresponding path name. If the given resource is not
found, raise a LookupError, whose message gives a pointer to the installation instructions for the NLTK
downloader." It also looks inside `.zip` files (e.g. `sentiment/vader_lexicon.zip`).

```python
import nltk
for res in ["tokenizers/punkt_tab/english/", "corpora/stopwords", "sentiment/vader_lexicon.zip"]:
    nltk.data.find(res)        # raises LookupError if missing -> fail the build
```

## punkt -> punkt_tab: what changed and why
- Release notes, NLTK 3.9 (August 2024): "Avoid need for pickled models, resolves security vulnerability
  CVE-2024-39705". 3.9.1 (Aug 2024): "Fixed bug that prevented wordnet from loading".
  3.9.2 (Oct 2025): "Update download checksums to use SHA256 in built index", "Only import tkinter if a GUI
  is needed", "add Python 3.13 support, drop Python 3.8 support", and a new env var
  `NLTK_DOWNLOADER_FORCE_INTERACTIVE_SHELL` (name reconstructed from a garbled scrape of the page).
- The old `punkt` package shipped pickled `PunktSentenceTokenizer` objects. Unpickling untrusted data can
  run arbitrary code. 3.9+ uses `PunktTokenizer`, which reads plain-text parameter files
  (`collocations.tab`, `sent_starters.txt`, `abbrev_types.txt`, `ortho_context.tab`; local source).
- Result: on 3.9+, `nltk.download("punkt")` alone is **not enough**. `sent_tokenize` raises `LookupError` for
  `tokenizers/punkt_tab/english/`.
- **Unverified on nltk.org**: release notes for 3.9.3 / 3.9.4 (the Pyodide version). The news page listed 3.9.2 as
  the latest entry when fetched.

## Offline / CI / Netlify usage
```bash
python -m nltk.downloader -d ./nltk_data punkt_tab stopwords vader_lexicon
export NLTK_DATA="$PWD/nltk_data"
python -c "import nltk; [nltk.data.find(r) for r in ['tokenizers/punkt_tab/english/','corpora/stopwords','sentiment/vader_lexicon.zip']]"
```
- Commit or cache `./nltk_data`, or vendor only what you use. Then CI needs no network access and the version stays fixed.
- In Pyodide, write the same files into the virtual filesystem (e.g. `/home/pyodide/nltk_data`), then
  `nltk.data.path.insert(0, that_dir)` **before** importing or using the tokenizers. The browser cannot call the
  downloader. Serve the files as static assets.

## Gotchas
- Downloading `punkt` instead of `punkt_tab` on 3.9+ gives a `LookupError` at tokenization time.
- The CLI's `-d DIR` does not add DIR to the search path. You must also set `NLTK_DATA` or `nltk.data.path`.
- `nltk.download()` with no arguments opens the interactive downloader (GUI or shell). Never call it in a build script.
- The default download dir can be a system path when you run as root. Always pass `-d` / `download_dir`.
- Data versions on the server change over time (e.g. the stopword list). Vendor the data to keep results reproducible.

## Applying this in OR Insight
- `netlify.toml` build: run the downloader into `./nltk_data` with `-q`. Then assert the three resources with
  `nltk.data.find` so a missing package fails the deploy.
- Copy `nltk_data/tokenizers/punkt_tab/english/`, `corpora/stopwords/english` and the VADER lexicon into the static
  bundle for the Pyodide worker. Mount them and prepend the path before the first `sent_tokenize`.
- Record the NLTK version (3.9.4 in browser) and data-package dates in the report's reproducibility section.
- If `punkt_tab` fails to load in the browser, fall back to `RegexpTokenizer` sentence/word splitting instead of crashing.
