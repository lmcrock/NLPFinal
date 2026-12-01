# 01 — Pyodide: getting started, running Python, type conversion

Sources:
- https://pyodide.org/en/stable/usage/quickstart.html
- https://pyodide.org/en/stable/usage/api/js-api.html
- https://pyodide.org/en/stable/usage/type-conversions.html

Retrieved: 2026-12-01

**Current stable Pyodide version on the docs: `314.0.8`** (page titles read "Version 314.0.8"; the version
selector lists 314.0.0–314.0.8 after 0.29.4. Pyodide switched from `0.x` to a `314.x` scheme (Python 3.14)).

## Loading from the CDN (pinned)

The quickstart gives this CDN URL:

```
https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js
```

- Classic script: `<script src="https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js"></script>` defines a
  global async `loadPyodide()`.
- ES module: `import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";`
  (this is the form used in the official web worker page, see 03).
- Quote: "The `pyodide.js` file defines a single async function called `loadPyodide()` which sets up the Python
  environment and returns the Pyodide top level namespace."
- Always pin the full version in the URL. Never use `latest` or `dev`.

```js
let pyodide = await loadPyodide();
console.log(pyodide.runPython(`
  import sys
  sys.version
`));
```

## `loadPyodide(options = {})` options (from js-api, v314.0.8)

| Option | Meaning |
|---|---|
| `indexURL` | "The URL from which Pyodide will load the main Pyodide runtime and packages. It is recommended that you leave this unchanged." Default: the URL `pyodide.js`/`pyodide.mjs` was loaded from, with the file name removed. |
| `packages` | "A list of packages to load as Pyodide is initializing." (e.g. `["nltk"]`) |
| `stdout`, `stderr`, `stdin` | Override standard output/error/input callbacks. |
| `env` | Environment variables to pass to Python. |
| `args` | Command-line args for Python. |
| `lockFileURL` / `lockFileContents` | Location/contents of `pyodide-lock.json`. |
| `packageBaseUrl` | Base URL for relative package file names. |
| `stdLibURL` | URL of `python_stdlib.zip`. |
| `checkAPIVersion` | Default true: throws if core and JS package versions differ. |
| `jsglobals` | Object used for the Python `js` module. |
| `fsInit` | Hook to modify the FS before the interpreter starts. |
| `convertNullToNone`, `toJsLiteralMap`, `pyproxyToStringRepr` | Opt into *old* behaviours (implies these changed in 314.x). |
| `fullStdLib` | "Deprecated: This option has no effect." |

## Running code

- `pyodide.runPython(code, options)`: synchronous. "If the code ends in an expression, it returns the result of
  the expression, translated to JavaScript objects."
- `pyodide.runPythonAsync(code, options)`: async, supports top-level `await`. "Returns a promise which resolves when
  execution completes." If the last statement is an expression (with no trailing `;`), the promise resolves to it.
- Shared options: `globals` (PyProxy dict, default `pyodide.globals`), `locals`, `filename` (default `"<exec>"`;
  a custom name makes tracebacks show source lines), `dedent` (default `true`).
- Important quote (runPythonAsync): "Since pyodide 0.18.0, you must call `loadPackagesFromImports()` to import any
  python packages referenced via `import` statements in your code. This function will no longer do it for you."
- "After importing Pyodide, only packages from the standard library are available."

## Globals

```js
pyodide.runPython("x = [3, 4]");
pyodide.globals.get("x").toJs();        // [3, 4]
pyodide.globals.set("x", "now a string");
pyodide.globals.set("square", x => x*x);
pyodide.runPython("square(3)");
```

From Python, the JS scope is reachable via `import js` (in a worker, that's the worker global scope, which has no DOM).
Other API: `pyodide.pyimport(mod_name)`, `pyodide.toPy(obj)`, `pyodide.registerJsModule(name, module)`,
`pyodide.version`, `pyodide.loadedPackages`, `pyodide.setInterruptBuffer(buf)`.

## Type conversion (Python → JS)

Implicitly converted: `int`→`Number` (or `BigInt`), `float`→`Number`, `str`→`String`, `bool`→`Boolean`,
`None`→`undefined`. Reverse: `undefined`→`None`, JS `null`→`pyodide.ffi.jsnull` (not `None`, in this version).

"Any of the types not listed above are shared between languages using proxies". A Python `list`/`dict` returned to
JS arrives as a **`PyProxy`**.

Explicit conversion with `proxy.toJs(options)`: `list`/`tuple`→`Array`, `set`→`Set`, `dict`→ see gotcha below.
Options: `depth`, `pyproxies`, `create_pyproxies`, `dict_converter`, `default_converter`, `eager_converter`.

## PyProxy lifetime and `destroy()`

- "To avoid memory leaks, you must store the `PyProxy` and `destroy()` it when you are done with it. Alternatively,
  you can declare the `PyProxy` with `using`."
- `destroy()`: "This will release the memory. Any further attempt to use the object will raise an error." The
  FinalizationRegistry may clean up eventually, but "there is no guarantee that the finalizer will be run in a timely
  manner so it is better to destroy the proxy explicitly."
- `proxy.copy()` makes another proxy to the same object.

```js
const fn = pyodide.globals.get("analyze");
try { const out = fn(text); /* string → no proxy */ } finally { fn.destroy(); }
```

## Gotchas

- **dict conversion default is ambiguous in 314.0.8 docs.** The type-conversions table says `dict`→`Object`, and
  the `toJsLiteralMap` option says the *old* behaviour was LiteralMap "instead of Object". But the `dict_converter`
  description still says `Map` "is the default behavior". UNVERIFIED which wins at runtime. Always pass
  `{dict_converter: Object.fromEntries}` explicitly, or (simplest) return a JSON **string** from Python.
- A `PyProxy` cannot be `postMessage`d (structured clone handles plain data only, see 05). Convert first.
- `runPython` blocks the thread it runs on. Run it in a worker.
- `loadPyodide` downloads several MB. Call it once and reuse the instance.
- `checkAPIVersion`: the `.js`/`.mjs` and the `.asm` files must come from the same version folder. Don't mix URLs.

## Applying this in OR Insight

- Pin `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs` in one constant (e.g. `PYODIDE_VERSION` in
  `worker.js`). Re-check the version on pyodide.org before release; the architecture doc says "vX.Y.Z".
- Use `loadPyodide({ packages: ["nltk"] })` (or `loadPackage("nltk")` after) and leave `indexURL` at its default.
- Have `live_analyzer.py` (owned by the NLTK expert) return `json.dumps(result)`, then `JSON.parse` in JS. This
  avoids PyProxy conversion and destroy bookkeeping entirely.
- Pass inputs with `pyodide.globals.set("INPUT_TEXT", text)` (a string, so no proxy), or get the `analyze` function
  once with `globals.get` and keep it for the worker's lifetime.
- Use `runPythonAsync(src, { filename: "live_analyzer.py" })` so tracebacks show source lines.
