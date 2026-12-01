// Playwright smoke test of the built site (owner: qa-engineer / Vera).
//
//   node tests/e2e/smoke.mjs [baseURL]
//
// Without a baseURL it serves ./site with `python3 -m http.server` on a free port.
// The pinned CDN assets (Chart.js 4.6.2 on jsDelivr, Pyodide 314.0.8 on jsDelivr) are served from
// local copies when VENDOR_DIR is set (sandboxes without jsDelivr access); otherwise the real CDN
// is used (e.g. against a Netlify Deploy Preview).
//   VENDOR_DIR layout: chartjs/package/dist/chart.umd.min.js, pyodide-dist/pyodide/<files>
import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import { readFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import net from "node:net";
import path from "node:path";

// CommonJS require so a globally installed playwright (NODE_PATH) or a local one both resolve.
const { chromium } = createRequire(import.meta.url)("playwright");
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../..");
const VENDOR = process.env.VENDOR_DIR;
const results = [];
const check = (name, ok, detail = "") => { results.push({ name, ok, detail }); console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? ` — ${detail}` : ""}`); };

const freePort = () => new Promise((res) => { const s = net.createServer(); s.listen(0, () => { const p = s.address().port; s.close(() => res(p)); }); });
const TYPES = { ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm", ".json": "application/json", ".zip": "application/zip", ".whl": "application/zip", ".map": "application/json" };

async function routeVendor(context) {
  if (!VENDOR) return;
  await context.route("https://cdn.jsdelivr.net/npm/chart.js@4.6.2/dist/chart.umd.min.js", async (route) => {
    route.fulfill({ status: 200, contentType: "text/javascript", body: await readFile(path.join(VENDOR, "chartjs/package/dist/chart.umd.min.js")) });
  });
  await context.route("https://cdn.jsdelivr.net/pyodide/v314.0.8/full/**", async (route) => {
    const name = new URL(route.request().url()).pathname.split("/").pop();
    const file = path.join(VENDOR, "pyodide-dist/pyodide", name);
    if (!existsSync(file)) return route.fulfill({ status: 404, body: `not vendored: ${name}` });
    route.fulfill({ status: 200, contentType: TYPES[path.extname(name)] || "application/octet-stream", body: await readFile(file),
      headers: { "Access-Control-Allow-Origin": "*" } });
  });
}

async function main() {
  let base = process.argv[2];
  let server = null;
  if (!base) {
    const port = await freePort();
    server = spawn("python3", ["-m", "http.server", String(port), "--bind", "127.0.0.1"], { cwd: path.join(ROOT, "site"), stdio: "ignore" });
    base = `http://127.0.0.1:${port}/`;
    for (let i = 0; i < 50; i++) { try { await fetch(base); break; } catch { await new Promise((r) => setTimeout(r, 100)); } }
  }
  const browser = await chromium.launch();
  try {
    // ---------------- desktop, light
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    context.setDefaultTimeout(30000);
    await routeVendor(context);
    const page = await context.newPage();
    const errors = [];
    page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
    page.on("pageerror", (e) => errors.push(String(e)));
    page.on("worker", (w) => w.on("console", (m) => { if (m.type() === "error") errors.push(`[worker] ${m.text()}`); }));

    await page.goto(base, { waitUntil: "load" });
    await page.waitForFunction(() => document.querySelector("#filter-status")?.textContent.startsWith("Showing"));
    check("dashboard loads data", true, await page.textContent("#filter-status"));
    check("synthetic badge visible", await page.isVisible(".site-header .badge.synthetic"));
    check("build-time banner text", (await page.textContent("#build-title")).includes("Build-time analysis — spaCy + NLTK, pre-computed during the Netlify build"));
    check("live banner text", (await page.textContent("#live-title")).includes("Live in-browser analysis — NLTK via Pyodide; spaCy does not run in the browser, so entities use the spaCy-exported gazetteer"));
    const kpis = await page.$$eval("#kpis .kpi", (n) => n.length);
    check("KPI tiles rendered", kpis >= 4, `${kpis} tiles`);
    const charts = await page.evaluate(() => ["chart-entities", "chart-issues", "chart-sentiment", "chart-segments", "chart-makers", "chart-terms", "chart-colls", "chart-eval"]
      .map((id) => !!(window.Chart && window.Chart.getChart(document.getElementById(id)))));
    check("all 8 charts rendered (Chart.js)", charts.every(Boolean), JSON.stringify(charts));
    check("no 'failure rate' wording", !(await page.textContent("body")).toLowerCase().includes("failure rate"));

    // filter interaction
    const before = await page.textContent("#filter-status");
    await page.selectOption("#f-category", "instrument");
    await page.waitForFunction((b) => document.querySelector("#filter-status").textContent !== b, before);
    check("category filter updates dashboard", (await page.textContent("#filter-status")).includes("category: instrument"));
    await page.selectOption("#f-role", "scrub_tech");
    check("role filter applies", (await page.textContent("#filter-status")).includes("role: scrub tech"));
    await page.click("#f-reset");

    // chart click -> explorer filter (click the first bar of the issues chart)
    await page.locator("#chart-issues").scrollIntoViewIfNeeded();
    const clicked = await page.evaluate(() => {
      const ch = window.Chart.getChart(document.getElementById("chart-issues"));
      const bar = ch.getDatasetMeta(0).data[0];
      const rect = ch.canvas.getBoundingClientRect();
      return { x: rect.left + bar.x - 5, y: rect.top + bar.y };
    });
    await page.mouse.click(clicked.x, clicked.y);
    await page.waitForSelector("#x-chips .chip", { timeout: 5000 }).catch(() => null);
    check("clicking an issue bar filters the explorer", (await page.$$("#x-chips .chip")).length === 1, await page.textContent("#x-chips").catch(() => ""));

    // explorer
    await page.fill("#x-search", "stapler");
    const n = await page.$$eval("#comment-list .comment", (x) => x.length);
    check("comment explorer search", n > 0, `${n} cards on page`);
    check("entity highlighting", (await page.$$("#comment-list mark.ent")).length > 0);

    // displaCy
    await page.waitForSelector("#displacy-ent .entities, #displacy-ent mark");
    check("displaCy entity HTML embedded", (await page.$$("#displacy-ent mark")).length > 0);
    check("displaCy dependency SVG embedded", !!(await page.$("#displacy-dep svg")));

    // live analyzer (Pyodide + NLTK)
    await page.fill("#live-text", "The linear stapler misfired twice in OR 4 and the metzenbalm scissors were dull, but the drapes are great.");
    const t0 = Date.now();
    await page.click("#live-run");
    await page.waitForSelector("#live-output:not([hidden])", { timeout: 180000 });
    const live = await page.textContent("#live-output");
    check("live analyzer returns a result", live.includes("Live · NLTK in Pyodide"), `${((Date.now() - t0) / 1000).toFixed(1)} s`);
    check("live gazetteer entities (incl. fuzzy match)", live.includes("stapler") && live.includes("fuzzy"));
    check("live issue keywords", live.toLowerCase().includes("misfire"));
    check("live issue callout separates issues from overall tone", !!(await page.$("#live-issues")) && (await page.textContent("#live-issues")).includes("Reported issues"));
    const livePy = await page.evaluate(async () => {
      const r = await fetch("data/comments.json").then((x) => x.json());
      return r.length;
    });
    check("comments.json served", livePy > 1000, `${livePy} comments`);

    // resources page
    await page.goto(new URL("resources.html", base).href);
    check("resources page: GitHub link", !!(await page.$('a[href="https://github.com/lmcrock/NLPFinal"]')));
    const teamRows = await page.$$eval("#team-t ~ .table-scroll tbody tr", (r) => r.length);
    check("resources page: agent team table", teamRows === 9, `${teamRows} rows`);
    check("resources page: docs links", (await page.$$('a[href^="https://github.com/lmcrock/NLPFinal/blob/main/docs/"]')).length >= 6);
    check("no console errors (desktop)", errors.length === 0, errors.slice(0, 3).join(" | "));
    await context.close();

    // ---------------- phone width, dark mode
    const phone = await browser.newContext({ viewport: { width: 320, height: 720 }, colorScheme: "dark", deviceScaleFactor: 2 });
    await routeVendor(phone);
    const p2 = await phone.newPage();
    const errors2 = [];
    p2.on("console", (m) => { if (m.type() === "error") errors2.push(m.text()); });
    p2.on("pageerror", (e) => errors2.push(String(e)));
    for (const url of [base, new URL("resources.html", base).href]) {
      await p2.goto(url, { waitUntil: "load" });
      if (url === base) await p2.waitForFunction(() => document.querySelector("#filter-status")?.textContent.startsWith("Showing"));
      const sw = await p2.evaluate(() => document.documentElement.scrollWidth);
      check(`no horizontal scroll at 320px (${url.endsWith("resources.html") ? "resources" : "dashboard"})`, sw <= 320, `scrollWidth=${sw}`);
    }
    const bg = await p2.evaluate(() => getComputedStyle(document.body).backgroundColor);
    check("dark mode applies", bg === "rgb(15, 20, 26)", bg);
    check("no console errors (phone/dark)", errors2.length === 0, errors2.slice(0, 3).join(" | "));
    await phone.close();
  } finally {
    await browser.close();
    server?.kill();
  }
  const failed = results.filter((r) => !r.ok);
  console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
  process.exit(failed.length ? 1 : 0);
}

main().catch((e) => { console.error(e); process.exit(1); });
