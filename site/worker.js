// Live analyzer Web Worker (owner: frontend-engineer / Juno; Python logic: nltk-expert / Lex).
// MODULE worker: current Pyodide requires `new Worker(url, { type: "module" })` (no importScripts).
// Runs NLTK 3.9.4 inside Pyodide 314.0.8. spaCy is NOT available in Pyodide, so entity tagging
// uses the gazetteer that the build exported from the spaCy EntityRuler patterns.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const base = new URL("./", self.location.href);
const url = (p) => new URL(p, base).href;
let py = null;
let initPromise = null;

const status = (message) => self.postMessage({ type: "status", message });

async function fetchText(p) {
  const r = await fetch(url(p));
  if (!r.ok) throw new Error(`${p}: HTTP ${r.status}`);
  return r.text();
}

async function init() {
  status("Loading the Python runtime (Pyodide 314.0.8)…");
  py = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/" });
  status("Loading NLTK 3.9.4…");
  await py.loadPackage("nltk");
  status("Loading NLTK data, OR lexicon and gazetteer…");
  const [zip, lex, gaz, textnorm, analyzer] = await Promise.all([
    fetch(url("nltk_data.zip")).then((r) => { if (!r.ok) throw new Error(`nltk_data.zip: HTTP ${r.status}`); return r.arrayBuffer(); }),
    fetchText("data/or_lexicon.json"),
    fetchText("data/or_gazetteer.json"),
    fetchText("py/textnorm.py"),
    fetchText("py/live_analyzer.py"),
  ]);
  py.unpackArchive(zip, "zip", { extractDir: "/" }); // archive top folder is nltk_data/ -> /nltk_data
  py.FS.mkdirTree("/home/pyodide/orinsight");
  py.FS.writeFile("/home/pyodide/orinsight/textnorm.py", textnorm);
  py.FS.writeFile("/home/pyodide/orinsight/live_analyzer.py", analyzer);
  py.globals.set("LEX_JSON", lex);
  py.globals.set("GAZ_JSON", gaz);
  await py.runPythonAsync(`
import sys
sys.path.insert(0, "/home/pyodide/orinsight")
import nltk
nltk.data.path.insert(0, "/nltk_data")
import live_analyzer
live_analyzer.configure(LEX_JSON, GAZ_JSON, "/nltk_data")
live_analyzer.analyze("warm up")
`);
  const nltkVersion = py.runPython("import nltk; nltk.__version__");
  self.postMessage({ type: "ready", nltk: nltkVersion });
}

self.onmessage = async (e) => {
  const msg = e.data || {};
  try {
    if (!initPromise) initPromise = init();
    await initPromise;
    if (msg.type === "analyze") {
      py.globals.set("INPUT_TEXT", String(msg.text || "").slice(0, 2000));
      const out = await py.runPythonAsync("live_analyzer.analyze(INPUT_TEXT)");
      self.postMessage({ type: "result", id: msg.id, result: JSON.parse(out) });
    }
  } catch (err) {
    if (msg.type === "init") initPromise = null;
    self.postMessage({ type: "error", id: msg.id ?? null, message: String(err && err.message ? err.message : err) });
  }
};
