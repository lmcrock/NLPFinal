# 06 — fetch() and static JSON

Sources:
- https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch
- https://developer.mozilla.org/en-US/docs/Web/API/RequestInit

Retrieved: 2026-12-01

## Canonical pattern (MDN, verbatim)

```js
async function getData() {
  const url = "https://example.org/products.json";
  try {
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`Response status: ${response.status}`);
    }
    const result = await response.json();
    console.log(result);
  } catch (error) {
    console.error(error.message);
  }
}
```

Key quote: "The `fetch()` function will reject the promise on some errors, but not if the server responds with an
error status like `404`: so we also check the response status and throw if it is not OK."

## Body readers (each returns a Promise)

`Response.json()`, `.text()`, `.arrayBuffer()`, `.blob()`, `.formData()`.
- `arrayBuffer()` is what `pyodide.unpackArchive` needs for the NLTK zip.
- `text()` is what we pass into Pyodide for the lexicon/gazetteer JSON (Python does `json.loads`).

**A body can only be read once.** "it's not possible to read the same response (or request) body more than once".
A second `response.json()` throws. Use `response.clone()` before reading if you need it twice.

## Aborting

```js
const controller = new AbortController();
const response = await fetch(url, { signal: controller.signal });
controller.abort();   // rejects the fetch
```

`signal`: "If this option is set, the request can be canceled by calling `abort()` on the corresponding
`AbortController`."

## CORS / mode

- Default `mode` is `cors`. Cross-origin responses need `Access-Control-Allow-Origin`.
- `same-origin` "disallows cross-origin requests completely". `no-cors` gives an opaque response, so don't use it.
- Our JSON lives on the same Netlify origin, so no CORS is involved.

## `cache` option (RequestInit, condensed from verbatim)

| Value | Behaviour |
|---|---|
| `default` | Fresh match → cache; stale match → conditional request; no match → network and store. |
| `no-store` | Network, no cache lookup, **does not** update the cache. |
| `reload` | Network, no cache lookup, **does** update the cache. |
| `no-cache` | Any match (fresh or stale) → conditional request; otherwise network. |
| `force-cache` | Any match (fresh or stale) → cache; otherwise network. |
| `only-if-cached` | Any match → cache; none → network error. Only with `mode: "same-origin"`. |

Freshness is decided by the server's HTTP caching headers (`Cache-Control`). For us, those are set in `netlify.toml`.

## Gotchas

- Always check `response.ok`. A missing `data/foo.json` on Netlify returns the 404 page (HTML), and `.json()` then
  throws a SyntaxError that hides the real cause.
- `await response.json()` can also throw on malformed JSON. Wrap both in one try/catch per panel.
- Load independent JSON files in parallel with `Promise.all` (or `Promise.allSettled`, so one failed panel doesn't
  blank the whole dashboard).
- Stale data after a redeploy: the architecture doc sets `Cache-Control: public, max-age=300` on `/data/*`, so a
  browser may show old JSON for up to 5 min. Use `cache: "no-cache"` for a forced refresh, or a build-hash query
  string (`summary.json?v=<buildId>`). Which one is up to the deploy engineer.
- `fetch` paths in a module worker resolve relative to the worker URL. Use root-absolute `/data/...`.

## Applying this in OR Insight

- One helper:
  `async function getJSON(path){ const r = await fetch(path); if(!r.ok) throw new Error(`${path}: ${r.status}`); return r.json(); }`
- On load: `Promise.allSettled([getJSON("/data/summary.json"), getJSON("/data/entities.json"), ...])`, then render
  each panel or its own error message (the file contract is in `docs/04` §6).
- Lazy-load the big `comments.json` only when the comments table is opened.
- In the worker: `arrayBuffer()` for `/nltk_data.zip`, and `text()` for `/data/or_lexicon.json` and
  `/data/or_gazetteer.json`.
- Caching headers live in `netlify.toml` (owned by the deploy engineer). Ask for a long `max-age` on
  `/nltk_data.zip` and a short one on `/data/*`.
