# 05 — Web Workers (MDN)

Sources:
- https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers
- https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker

Retrieved: 2026-12-01

## What a worker is

MDN: "Web Workers are a simple means for web content to run scripts in background threads. The worker thread can
perform tasks without interfering with the user interface. In addition, they can make network requests using the
`fetch()` or `XMLHttpRequest` APIs."

## Constructor: `new Worker(url)` / `new Worker(url, options)`

| Option | Default | Notes |
|---|---|---|
| `type` | `classic` | `"module"` makes the script an ES module (needed for Pyodide 314.x, see 03). |
| `credentials` | `same-origin` | Credentials only for same-origin requests. |
| `name` | — | Identifying name for the `DedicatedWorkerGlobalScope`, "mainly useful for debugging purposes". |

- Same-origin: "The `url` must be same-origin with the caller's document, or a `blob:` or `data:` URL."
- Exceptions: `SecurityError` (not allowed to start workers or same-origin violated), `NetworkError` ("if the MIME
  type of the worker script is incorrect"), `SyntaxError` (`url` can't be parsed).

## Messaging

```js
// main
const myWorker = new Worker("worker.js");
myWorker.postMessage([first.value, second.value]);
myWorker.onmessage = (e) => { result.textContent = e.data; };

// worker
onmessage = (e) => {
  const workerResult = `Result: ${e.data[0] * e.data[1]}`;
  postMessage(workerResult);
};
```

- Data is **copied, not shared** (structured clone). The MDN example posts `{ lastUpdate: new Date() }`.
- Transferables move ownership instead of copying:
  `worker.postMessage(uInt8Array.buffer, [uInt8Array.buffer]);`
- Functions, DOM nodes and Pyodide PyProxies can't be cloned. Send plain objects/strings.

## Terminating

- From main: `myWorker.terminate();` kills the worker immediately.
- From inside the worker: `close()` (the method exists on the worker global scope; not shown in a code example on
  the page read).

## Error handling

```js
worker.onerror = (error) => {
  console.log(`Worker error: ${error.message}`);
  throw error;
};
```

Error event fields: `message` ("A human-readable error message"), `filename`, `lineno`.
*(`messageerror`, fired when a message can't be deserialized, exists in the Worker API but wasn't on the page read.
It's marked unverified here.)*

## `importScripts()` (classic workers only)

`importScripts("foo.js", "bar.js")` loads and runs scripts synchronously, in argument order. Cross-origin scripts are
allowed. If loading fails, `NETWORK_ERROR` is thrown and the code after it doesn't run.
**Not available in module workers.** Pyodide 314.x does not support classic workers anyway.

## What workers can / cannot use

- Cannot: "You can't directly manipulate the DOM from inside a worker, or use some default methods and properties of
  the `window` object." Use `self`, not `window`.
- Can: `Navigator`, `fetch()`, `Array`/`Date`/`Math`/`String`, `setTimeout()`/`setInterval()`, WebSockets,
  IndexedDB, `XMLHttpRequest` (`responseXML` is always `null`).

## Gotchas

- A worker that throws during **module evaluation** (e.g. a bad CDN import URL) fires `onerror` on the main
  thread. Always attach `onerror` and surface a user-visible error state.
- `onmessage` replaces itself on reassignment. Prefer `addEventListener("message", …)` when several consumers listen
  (the Pyodide id pattern does this).
- Relative URLs in the worker resolve against the worker script's URL.
- Netlify serves `.js` with a JavaScript MIME type by default. A wrong MIME type gives `NetworkError`. (Verify this
  if `worker.js` is ever renamed to `.mjs`; the deploy engineer can add a header in `netlify.toml` if needed.)
- Workers are not free. Use one long-lived worker for Pyodide; don't create one per request.

## Applying this in OR Insight

- `const w = new Worker("/worker.js", { type: "module", name: "or-insight-pyodide" });` (the name helps in DevTools).
- Attach `w.onerror` to set the analyze box to "Live analysis unavailable"; the dashboard still works without it.
- Post only `{id, type, text}` and receive plain JSON objects (parsed from Python's `json.dumps`).
- Offer a "Cancel / reset" path: `w.terminate()` and then recreate the worker if a run hangs. Note that this pays
  the Pyodide load cost again.
