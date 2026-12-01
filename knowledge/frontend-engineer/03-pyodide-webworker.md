# 03 — Pyodide in a Web Worker (official pattern)

Sources:
- https://pyodide.org/en/stable/usage/webworker.html
- https://developer.mozilla.org/en-US/docs/Web/API/Worker/Worker (for the `type` option)

Retrieved: 2026-12-01 (docs version 314.0.8)

## Critical change: module worker required

Verbatim note at the top of the official page:

> "Pyodide requires a module-type worker because `pyodide.asm.mjs` is an ES module. Classic workers using
> `importScripts()` are not supported."

So the sketch in `docs/04-netlify-architecture.md` §3 (`importScripts(".../pyodide.js")`) is **outdated for
314.x**. Use `new Worker(url, { type: "module" })` and `import { loadPyodide } from ".../pyodide.mjs"`.

## Why a worker

- "A lot of Python programs do long-running synchronous computations. Running them in the main thread blocks the UI.
  Using a web worker is advantageous because the Python code runs in a separate thread from your UI and does not
  impact your application's responsiveness."
- Downside: "you cannot directly share globals between a worker and the main thread. In particular, a worker cannot
  directly manipulate the DOM."

## Official worker (verbatim, v314.0.8)

```js
// webworker.mjs
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

let pyodideReadyPromise = loadPyodide();

self.onmessage = async (event) => {
  // make sure loading is done
  const pyodide = await pyodideReadyPromise;
  const { id, python, context } = event.data;
  // Now load any packages we need, run the code, and send the result back.
  await pyodide.loadPackagesFromImports(python);
  // make a Python dictionary with the data from `context`
  const dict = pyodide.globals.get("dict");
  const globals = dict(Object.entries(context));
  try {
    // Execute the python code in this context
    const result = await pyodide.runPythonAsync(python, { globals });
    self.postMessage({ result, id });
  } catch (error) {
    self.postMessage({ error: error.message, id });
  }
};
```

Key ideas: start `loadPyodide()` **immediately** at worker start (a promise), and `await` it in each message handler;
catch Python exceptions and send `error.message` back instead of letting the worker crash.

## Official main-thread API (condensed from verbatim)

```js
// workerApi.mjs
function getPromiseAndResolve() {
  let resolve;
  let promise = new Promise((res) => { resolve = res; });
  return { promise, resolve };
}
let lastId = 1;
function getId() { return lastId++; }

function requestResponse(worker, msg) {
  const { promise, resolve } = getPromiseAndResolve();
  const idWorker = getId();
  worker.addEventListener("message", function listener(event) {
    if (event.data?.id !== idWorker) return;
    worker.removeEventListener("message", listener);
    const { id, ...rest } = event.data;
    resolve(rest);
  });
  worker.postMessage({ id: idWorker, ...msg });
  return promise;
}

const pyodideWorker = new Worker("./webworker.mjs", { type: "module" });

export function asyncRun(script, context) {
  return requestResponse(pyodideWorker, { context, python: script });
}
```

Consumer: `const { result, error } = await asyncRun(script, context);`

The **id correlation** pattern matters when the user types fast and several requests are in flight.

## Gotchas

- The official example runs *arbitrary* Python sent from the page. For OR Insight, send **data only**
  (`{id, type:"analyze", text}`) and run a fixed function. Never `runPython` user text as code.
- The official sample builds a fresh `globals` dict per message; that dict PyProxy is not destroyed in the sample
  (a small leak). If you copy the pattern, `globals.destroy()` and `dict.destroy()` after use.
- The `result` is posted with `postMessage`. It must be structured-cloneable. A PyProxy is not, so return a string or
  call `.toJs(...)` first.
- The worker URL must be same-origin (or `blob:`/`data:`). The worker may still `import` Pyodide from jsDelivr.
- Module workers can't use `importScripts()`; use static `import` / dynamic `import()`.
- The official page does not show progress/ready messages or `onerror` handling. Add those (see 05).

## Applying this in OR Insight

- `site/worker.js` must be a **module worker**: `new Worker("/worker.js", { type: "module" })`, with
  `import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs"` at the top.
  Tell the deploy engineer, since `docs/04` §3 still shows `importScripts`.
- Message protocol (suggested): main→worker `{id, type:"analyze", text}`; worker→main `{type:"status", stage}`,
  `{type:"ready"}`, `{id, result}` or `{id, error}`.
- In the worker: `const ready = init()`, where `init()` does loadPyodide → loadPackage("nltk") → fetch+unpack
  `/nltk_data.zip` → fetch lexicon/gazetteer JSON → run `/py/live_analyzer.py` (written by the NLTK expert).
  Each message awaits `ready`.
- Debounce input (about 300 ms) on the main thread, and drop responses whose `id` isn't the latest.
- Create the worker lazily (on first focus of the analyze box, or after the dashboard has rendered) so the
  dashboard's JSON fetches are not competing with the Pyodide download.
