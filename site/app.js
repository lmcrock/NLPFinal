// OR Insight front-end (owner: frontend-engineer / Juno). Vanilla ES module, no framework, no backend.
// Build-time results come from static JSON in data/; live analysis runs NLTK in Pyodide (worker.js).
import { filterComments, sentimentByCategory, entitySentiment, issueCounts, makerStats, segmentMeans, sentimentCounts } from "./charts/aggregate.js";
import { renderEntities } from "./charts/entities.js";
import { renderIssues } from "./charts/issues.js";
import { renderSentiment } from "./charts/sentiment.js";
import { renderSegments } from "./charts/segments.js";
import { renderManufacturers } from "./charts/manufacturers.js";
import { renderTerms } from "./charts/terms.js";
import { renderCollocations } from "./charts/collocations.js";
import { renderEval } from "./charts/evaluation.js";
import { table, fmt, pct } from "./charts/common.js";

const $ = (sel) => document.querySelector(sel);
const el = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (v !== undefined && v !== null && v !== false) n.setAttribute(k, v === true ? "" : v);
  }
  kids.flat().forEach((c) => n.append(c instanceof Node ? c : document.createTextNode(String(c))));
  return n;
};
const pretty = (s) => (s == null ? "—" : String(s).replace(/_/g, " "));
const LABEL_CLASS = { positive: "pos", neutral: "neu", negative: "neg" };
const CUSTOM = new Set(["INSTRUMENT", "SUPPLY", "EQUIPMENT", "MANUFACTURER"]);

const state = {
  data: null,
  filters: { source: "", category: "", role: "", service_line: "" },
  explorer: { q: "", sentiment: "", sort: "id", entity: null, issue: null, page: 0 },
};
const PAGE = 20;

async function getJSON(path) {
  const res = await fetch(path, { cache: "no-cache" });
  if (!res.ok) throw new Error(`${path}: HTTP ${res.status}`);
  return res.json();
}

async function loadData() {
  const names = ["summary", "comments", "terms", "collocations", "linguistics", "eval", "or_catalog"];
  const vals = await Promise.all(names.map((n) => getJSON(`data/${n}.json`)));
  return Object.fromEntries(names.map((n, i) => [n, vals[i]]));
}

// ---------------------------------------------------------------- theme
function setupTheme() {
  const btn = $("#theme-toggle");
  const order = ["auto", "dark", "light"];
  const current = () => document.documentElement.dataset.theme || "auto";
  const label = () => { btn.textContent = `Theme: ${current()}`; };
  label();
  btn.addEventListener("click", () => {
    const next = order[(order.indexOf(current()) + 1) % order.length];
    if (next === "auto") delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = next;
    try { localStorage.setItem("or-insight-theme", next); } catch (e) { /* storage unavailable */ }
    label();
    if (state.data) { renderAll(); renderEvaluation(); }
  });
  window.matchMedia?.("(prefers-color-scheme: dark)").addEventListener?.("change", () => state.data && renderAll());
}

// ---------------------------------------------------------------- filters
function setupFilters() {
  const s = state.data.summary.counts;
  const fill = (id, obj) => {
    const sel = $(id);
    Object.keys(obj).filter((k) => k !== "n/a").forEach((k) => sel.append(el("option", { value: k, text: `${pretty(k)} (${obj[k]})` })));
  };
  fill("#f-source", s.by_source);
  fill("#f-category", s.by_category);
  fill("#f-role", s.by_role);
  fill("#f-service", s.by_service_line);
  $("#filters").addEventListener("change", (e) => {
    state.filters[e.target.name] = e.target.value;
    state.explorer.page = 0;
    renderAll();
  });
  $("#f-reset").addEventListener("click", () => {
    Object.keys(state.filters).forEach((k) => { state.filters[k] = ""; });
    $("#filters").reset();
    state.explorer.entity = null; state.explorer.issue = null; state.explorer.page = 0;
    renderAll();
  });
}

function filtered() {
  return filterComments(state.data.comments, state.filters);
}

// ---------------------------------------------------------------- KPIs
function renderKPIs(rows) {
  const sc = sentimentCounts(rows);
  const n = rows.length || 1;
  const mean = rows.reduce((a, c) => a + c.compound, 0) / n;
  const changed = rows.filter((c) => labelOf(c.stock_compound) !== c.label).length;
  const issues = issueCounts(rows, state.data.or_catalog);
  const tiles = [
    ["Comments", rows.length.toLocaleString(), state.data.summary.is_synthetic_only ? "all synthetic" : "synthetic + MAUDE"],
    ["Negative", pct(sc.negative / n), `${sc.negative} comments (VADER + OR lexicon)`],
    ["Mean compound", fmt(mean), "−1 negative … +1 positive"],
    ["Top issue", issues[0] ? issues[0].name : "—", issues[0] ? `${issues[0].count} comments` : ""],
    ["OR lexicon changed", changed.toLocaleString(), "labels vs. stock VADER"],
  ];
  $("#kpis").replaceChildren(...tiles.map(([l, v, note]) =>
    el("div", { class: "kpi" }, el("div", { class: "label", text: l }), el("div", { class: "value", text: v }), el("div", { class: "note", text: note }))));
}
const labelOf = (v) => (v >= 0.05 ? "positive" : v <= -0.05 ? "negative" : "neutral");

// ---------------------------------------------------------------- charts
function termsFor(mode) {
  const t = state.data.terms;
  const f = state.filters;
  if (f.category && t.by_category[f.category]) return [t.by_category[f.category], `ConditionalFreqDist · category = ${pretty(f.category)} (all sentiments)`];
  if (f.role && t.by_role[f.role]) return [t.by_role[f.role], `ConditionalFreqDist · role = ${pretty(f.role)} (all sentiments)`];
  if (f.service_line && t.by_service_line[f.service_line]) return [t.by_service_line[f.service_line], `ConditionalFreqDist · service line = ${pretty(f.service_line)} (all sentiments)`];
  if (f.source && t.by_source[f.source]) return [t.by_source[f.source], `ConditionalFreqDist · source = ${f.source}`];
  return [t[mode], `FreqDist · ${mode === "overall" ? "all" : mode} comments`];
}

function renderCharts(rows) {
  const cat = state.data.or_catalog;
  const ents = entitySentiment(rows, cat);
  const info = renderEntities($("#chart-entities"), $("#t-entities"), ents, {
    onSelect: (r) => { state.explorer.entity = { id: r.id, name: r.name }; state.explorer.page = 0; renderExplorer(); $("#explorer").scrollIntoView({ behavior: "smooth" }); },
  });
  $("#c-entities-sub").textContent = `Mean VADER compound of the opinions spaCy linked to each item (−1 … +1). Top ${info.shown} items with n ≥ 3${info.hiddenLowN ? `; ${info.hiddenLowN} low-n items only in the table` : ""}. Click a bar to see those comments.`;
  renderIssues($("#chart-issues"), $("#t-issues"), issueCounts(rows, cat), {
    total: rows.length,
    onSelect: (r) => { state.explorer.issue = { id: r.id, name: r.name }; state.explorer.page = 0; renderExplorer(); $("#explorer").scrollIntoView({ behavior: "smooth" }); },
  });
  renderSentiment($("#chart-sentiment"), $("#t-sentiment"), sentimentByCategory(rows));
  const dim = $("#seg-dim").value;
  renderSegments($("#chart-segments"), $("#t-segments"), segmentMeans(rows, dim), pretty(dim));
  renderManufacturers($("#chart-makers"), $("#t-makers"), makerStats(rows));
  const [termRows, caption] = termsFor($("#terms-mode").value);
  $("#c-terms-sub").textContent = `NLTK ${caption}. Tokens after OR normalization and the custom stopword list (negations kept; multi-word items joined with _). Pre-computed at build time.`;
  renderTerms($("#chart-terms"), $("#t-terms"), termRows, caption);
  renderColls();
}

function renderColls() {
  const n = Number($("#coll-n").value);
  let measure = $("#coll-measure").value;
  if (n === 3) { measure = "likelihood_ratio"; $("#coll-measure").value = measure; }
  $("#coll-measure").querySelector('option[value="pmi"]').disabled = n === 3;
  const cat = state.filters.category || "all";
  const src = state.filters.source || "all";
  let rows = state.data.collocations.filter((r) => r.n === n && r.measure === measure && r.category === cat && r.source === (cat === "all" ? src : "all"));
  let scope = cat !== "all" ? `category = ${pretty(cat)}` : src !== "all" ? `source = ${src}` : "all negative comments";
  if (!rows.length) {
    rows = state.data.collocations.filter((r) => r.n === n && r.measure === measure && r.category === "all" && r.source === "all");
    scope = "all negative comments (no list for this filter)";
  }
  const label = measure === "pmi" ? "PMI" : "Likelihood ratio";
  $("#c-coll-sub").textContent = `NLTK ${n === 2 ? "Bigram" : "Trigram"}CollocationFinder over ${scope}; frequency filter ≥ 3, stopwords removed; ranked by ${label}. Role and service-line filters do not apply (pre-computed).`;
  renderCollocations($("#chart-colls"), $("#t-colls"), rows, label);
}

function renderConcordance() {
  const box = $("#concordance");
  const conc = state.data.terms.concordance || {};
  box.replaceChildren(...Object.entries(conc).map(([w, lines]) =>
    el("div", {}, el("h4", { text: `“${w}”` }), el("pre", { class: "small", style: "white-space:pre-wrap;overflow-wrap:anywhere", text: lines.join("\n") }))));
}

// ---------------------------------------------------------------- spaCy panel
function renderLinguistics() {
  const L = state.data.linguistics;
  $("#pipe-names").textContent = `${L.model} (spaCy ${L.spacy_version}): ${L.pipeline.join(" → ")}`;
  table($("#label-counts"), ["Entity label", "Count"], Object.entries(L.label_counts).map(([k, v]) => [k, v]), [1]);
  table($("#lemma-forms"), ["Issue", "Surface forms → count"], Object.entries(L.issue_lemma_forms).map(([k, v]) => [pretty(k), Object.entries(v).map(([f, c]) => `${f} ${c}`).join(", ")]));
  table($("#chunk-cands"), ["Root lemma", "Count"], L.noun_chunk_candidates.slice(0, 12).map((r) => [r.lemma, r.count]), [1]);
  const tabs = $("#showcase-tabs");
  tabs.replaceChildren(...L.displacy.map((s, i) => el("button", { type: "button", class: "chip", "aria-pressed": i === 0 ? "true" : "false", "data-i": i, text: `${i + 1}. ${s.title}` })));
  tabs.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-i]");
    if (!b) return;
    tabs.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
    showShowcase(Number(b.dataset.i));
  });
  if (L.displacy.length) showShowcase(0);
  const ag = L.gazetteer_agreement;
  $("#ling-sub").textContent = `Pre-rendered with displaCy at build time; spaCy does not run in your browser. The live analyzer's gazetteer tagging agrees with the build-time EntityRuler on this corpus with F1 ${ag.f1} (P ${ag.precision}, R ${ag.recall}).`;
}

async function showShowcase(i) {
  const s = state.data.linguistics.displacy[i];
  const [ent, dep] = await Promise.all([fetch(`data/${s.ent_file}`).then((r) => r.text()), fetch(`data/${s.dep_file}`).then((r) => r.text())]);
  // Our own build-time displaCy output (same origin) — the one place HTML is inserted directly.
  $("#displacy-ent").innerHTML = ent;
  $("#displacy-dep").innerHTML = dep;
  $("#displacy-dep").querySelector("svg")?.setAttribute("aria-label", `Dependency parse of: ${s.text}`);
  const stock = new Map(s.stock_ner.map((e) => [e.text, e.label]));
  const rows = s.ruler_ner.map((e) => [e.text, stock.get(e.text) ?? "—", e.label, e.id ?? "—"]);
  s.stock_ner.filter((e) => !s.ruler_ner.some((r) => r.text === e.text)).forEach((e) => rows.push([e.text, e.label, "(replaced / none)", "—"]));
  table($("#ner-compare"), ["Span", "Stock en_core_web_sm", "With OR EntityRuler", "Canonical id"], rows);
  table($("#aspect-table"), ["Aspect", "Opinion", "Negated", "VADER", "Method"],
    s.aspects.map((a) => [a.aspect_text, a.opinion ?? "(sentence)", a.negated ? "yes" : "no", fmt(a.score), a.method]), [3]);
  table($("#token-table"), ["Token", "Lemma", "POS", "Dep", "Head"], s.tokens.map((t) => [t.text, t.lemma, t.pos, t.dep, t.head]));
}

// ---------------------------------------------------------------- evaluation
function renderEvaluation() {
  const ev = state.data.eval;
  renderEval($("#chart-eval"), $("#t-eval"), ev);
  const tg = ev.team_gold;
  $("#eval-sub").textContent = tg
    ? `Team gold set: ${tg.n} synthetic comments hand-labeled by the team from the text alone (${tg.annotators.join("; ")}). Template-derived labels (n=${ev.template_derived.n}) are the generator's intended polarity — not human labels — and are reported separately.`
    : "No team gold labels found; showing template-derived labels only.";
  if (ev.ruler) {
    const per = ev.ruler.per_label;
    const rows = Object.entries(per).map(([k, v]) => [k, v.support, v.P.toFixed(3), v.R.toFixed(3), v.F1.toFixed(3)]);
    rows.push(["Micro (exact span)", "", ev.ruler.micro.P.toFixed(3), ev.ruler.micro.R.toFixed(3), ev.ruler.micro.F1.toFixed(3)]);
    rows.push(["Micro (lenient overlap)", "", ev.ruler.lenient_overlap_micro.P.toFixed(3), ev.ruler.lenient_overlap_micro.R.toFixed(3), ev.ruler.lenient_overlap_micro.F1.toFixed(3)]);
    table($("#t-ruler"), ["Label", "Gold spans", "Precision", "Recall", "F1"], rows, [1, 2, 3, 4]);
    const conf = ev.vader_tuned.confusion;
    const cls = ["negative", "neutral", "positive"];
    table($("#t-confusion"), ["Gold \\ predicted", ...cls], cls.map((g) => [g, ...cls.map((p) => conf[g][p])]), [1, 2, 3]);
  }
  const iss = ev.template_derived.issues;
  $("#eval-notes").textContent = `${ev.kappa ? `Cohen's κ (team labels vs. template intent) = ${ev.kappa.team_vs_template}; this is label-source agreement, not inter-annotator agreement (one annotation pass). ` : ""}Issue Matcher vs. template issue ids: P ${iss.P}, R ${iss.R}, F1 ${iss.F1}. Thresholds: positive ≥ 0.05, negative ≤ −0.05.`;
}

// ---------------------------------------------------------------- explorer
function highlight(c) {
  const spans = [];
  c.entities.filter((e) => CUSTOM.has(e.label)).forEach((e) => spans.push({ start: e.start, end: e.end, label: e.label }));
  c.issue_spans.forEach((s) => { if (!spans.some((x) => s.start < x.end && x.start < s.end)) spans.push({ start: s.start, end: s.end, label: "ISSUE" }); });
  spans.sort((a, b) => a.start - b.start);
  const frag = document.createDocumentFragment();
  let i = 0;
  for (const s of spans) {
    if (s.start < i) continue;
    frag.append(c.text.slice(i, s.start));
    frag.append(el("mark", { class: `ent ${s.label}`, title: s.label }, c.text.slice(s.start, s.end), el("span", { class: "ent-label", text: s.label })));
    i = s.end;
  }
  frag.append(c.text.slice(i));
  return frag;
}

function commentCard(c) {
  const meta = el("div", { class: "meta" },
    el("span", { class: "badge synthetic", text: c.is_synthetic ? "Synthetic" : "MAUDE" }),
    el("span", { class: `badge ${LABEL_CLASS[c.label]}`, text: `${c.label} ${fmt(c.compound)}` }),
    c.label === "positive" && c.issues.length ? el("span", { class: "badge warn", text: "⚠ positive tone · issue reported" }) : "",
    el("span", { class: "badge", text: pretty(c.category) }),
    c.role ? el("span", { class: "badge", text: pretty(c.role) }) : "",
    c.service_line ? el("span", { class: "badge", text: pretty(c.service_line) }) : "",
    el("span", { class: "small muted", text: c.id }));
  const details = el("details", {}, el("summary", { text: "NLP details (build-time)" }));
  const dl = el("dl", { class: "kv" });
  const add = (k, v) => dl.append(el("dt", { text: k }), el("dd", { text: v }));
  add("Sentences (NLTK VADER)", c.sentences.map((s) => `${fmt(s.compound)}  ${s.text}`).join("  |  "));
  add("Stock VADER", `${fmt(c.stock_compound)} (${labelOf(c.stock_compound)})`);
  add("Aspects (spaCy deps)", c.aspects.map((a) => `${a.aspect_text} ← ${a.opinion ?? "sentence"}${a.negated ? " [neg]" : ""} ${fmt(a.score)} (${a.method})`).join("; ") || "—");
  add("Issues (Matcher)", c.issues.map(pretty).join(", ") || "—");
  add("Noun chunks", c.noun_chunks.join(" · ") || "—");
  add("Lemmas", c.lemmas.map(([t, l]) => `${t}→${l}`).join(", ") || "—");
  add("Other NER", c.entities.filter((e) => !CUSTOM.has(e.label)).map((e) => `${e.text} (${e.label})`).join(", ") || "—");
  add("Keywords (NLTK)", c.keywords.join(", "));
  details.append(dl);
  return el("li", { class: `comment ${c.label}` }, meta, el("p", { class: "text" }, highlight(c)), details);
}

function renderExplorer() {
  const x = state.explorer;
  let rows = filtered();
  const q = x.q.trim().toLowerCase();
  if (q) rows = rows.filter((c) => c.text.toLowerCase().includes(q));
  if (x.sentiment) rows = rows.filter((c) => c.label === x.sentiment);
  if (x.entity) rows = rows.filter((c) => c.aspects.some((a) => a.entity_id === x.entity.id) || c.entities.some((e) => e.id === x.entity.id));
  if (x.issue) rows = rows.filter((c) => c.issues.includes(x.issue.id));
  if (x.sort === "neg") rows = [...rows].sort((a, b) => a.compound - b.compound);
  if (x.sort === "pos") rows = [...rows].sort((a, b) => b.compound - a.compound);
  const pages = Math.max(1, Math.ceil(rows.length / PAGE));
  x.page = Math.min(x.page, pages - 1);
  const slice = rows.slice(x.page * PAGE, x.page * PAGE + PAGE);
  $("#comment-list").replaceChildren(...slice.map(commentCard));
  $("#x-status").textContent = `${rows.length.toLocaleString()} comments match.`;
  $("#x-page").textContent = `Page ${x.page + 1} of ${pages}`;
  $("#x-prev").disabled = x.page === 0;
  $("#x-next").disabled = x.page >= pages - 1;
  const chips = [];
  if (x.entity) chips.push(el("button", { type: "button", class: "chip", "aria-pressed": "true", "data-clear": "entity", text: `Item: ${x.entity.name} ✕` }));
  if (x.issue) chips.push(el("button", { type: "button", class: "chip", "aria-pressed": "true", "data-clear": "issue", text: `Issue: ${x.issue.name} ✕` }));
  $("#x-chips").replaceChildren(...chips);
}

function setupExplorer() {
  $("#x-search").addEventListener("input", (e) => { state.explorer.q = e.target.value; state.explorer.page = 0; renderExplorer(); });
  $("#x-sent").addEventListener("change", (e) => { state.explorer.sentiment = e.target.value; state.explorer.page = 0; renderExplorer(); });
  $("#x-sort").addEventListener("change", (e) => { state.explorer.sort = e.target.value; renderExplorer(); });
  $("#x-prev").addEventListener("click", () => { state.explorer.page -= 1; renderExplorer(); });
  $("#x-next").addEventListener("click", () => { state.explorer.page += 1; renderExplorer(); });
  $("#x-chips").addEventListener("click", (e) => {
    const b = e.target.closest("[data-clear]");
    if (b) { state.explorer[b.dataset.clear] = null; renderExplorer(); }
  });
}

// ---------------------------------------------------------------- render all
function renderAll() {
  const rows = filtered();
  const f = state.filters;
  const active = Object.entries(f).filter(([, v]) => v).map(([k, v]) => `${pretty(k)}: ${pretty(v)}`);
  $("#filter-status").textContent = `Showing ${rows.length.toLocaleString()} of ${state.data.comments.length.toLocaleString()} comments${active.length ? ` (${active.join(", ")})` : ""}.`;
  renderKPIs(rows);
  renderCharts(rows);
  renderExplorer();
}

// ---------------------------------------------------------------- live analyzer
let worker = null;
let ready = null;
let reqId = 0;
const pending = new Map();

function setStatus(msg, kind = "busy") {
  const s = $("#live-status");
  s.classList.toggle("error", kind === "error");
  s.replaceChildren(...(kind === "busy" ? [el("span", { class: "spinner", "aria-hidden": "true" })] : []), el("span", { text: msg }));
}

function startWorker() {
  if (ready) return ready;
  setStatus("Loading Python NLP engine… (Pyodide 314.0.8 + NLTK 3.9.4)");
  worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  ready = new Promise((resolve, reject) => {
    worker.onmessage = (e) => {
      const m = e.data;
      if (m.type === "status") setStatus(m.message);
      else if (m.type === "ready") { setStatus(`Python NLP engine ready (NLTK ${m.nltk}).`, "ok"); resolve(); }
      else if (m.type === "result") { pending.get(m.id)?.resolve(m.result); pending.delete(m.id); }
      else if (m.type === "error") {
        const err = new Error(m.message);
        if (m.id != null && pending.has(m.id)) { pending.get(m.id).reject(err); pending.delete(m.id); } else reject(err);
      }
    };
    worker.onerror = (e) => reject(new Error(e.message || "Worker failed to start"));
  });
  ready.catch((err) => { setStatus(`Could not load the Python engine: ${err.message}`, "error"); ready = null; });
  worker.postMessage({ type: "init" });
  return ready;
}

function analyzeLive(text) {
  const id = ++reqId;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    worker.postMessage({ type: "analyze", id, text });
  });
}

function renderLive(r) {
  const out = $("#live-output");
  const cls = LABEL_CLASS[r.label];
  const head = el("div", { class: "result-head" },
    el("span", { class: `score-big`, style: `color: var(--${cls})`, text: fmt(r.compound) }),
    el("span", { class: `badge ${cls}`, text: r.label }),
    el("span", { class: "small muted", text: `stock VADER ${fmt(r.stock_compound)} (${r.stock_label}) → with OR lexicon ${fmt(r.compound)}` }));
  const sentT = el("div", { class: "table-scroll" });
  table(sentT, ["Sentence", "Compound", "Label"], r.sentences.map((s) => [s.text, fmt(s.compound), s.label]), [1]);
  const entT = el("div", { class: "table-scroll" });
  table(entT, ["Text", "Label", "Canonical id", "Match"], r.entities.map((e) => [e.text, e.label, e.id, e.fuzzy ? "fuzzy (edit distance ≤ 2)" : "gazetteer"]));
  const lexHits = r.lexicon_hits || [];
  const lexT = el("div", { class: "table-scroll" });
  table(lexT, ["Word", "OR lexicon", "Stock VADER"], lexHits.map((h) => [h.negated ? `${h.word} (negated${h.negator ? ` by “${h.negator}”` : ""})` : h.word, h.or_score, h.stock_score ?? "not in stock lexicon"]), [1, 2]);
  const names = (r.entities || []).map((e) => e.id ? pretty(e.id) : e.text);
  const related = (i) => (i.entities && i.entities.length ? i.entities.map((e) => (typeof e === "string" ? pretty(e) : pretty(e.id || e.text))) : [...new Set(names)]);
  const alert = r.issue_alert || r.issues.length
    ? el("div", { class: "issue-callout", id: "live-issues", role: "group", "aria-label": "Reported issues" },
        el("strong", { text: "⚠ Reported issues" }),
        r.overall_vs_issue === "positive_with_issue" ? el("p", { id: "live-mixed-note", text: "Overall tone is positive, but an equipment/supply issue was reported." }) : "",
        el("ul", {}, r.issues.map((i) => el("li", { text: `${pretty(i.id)}: “${i.text}”${related(i).length ? ` (related: ${related(i).join(", ")})` : ""}` }))))
    : "";
  const lexNote = r.lexicon_note ? el("p", { class: "small muted", id: "live-lexicon-note", text: r.lexicon_note }) : "";
  out.replaceChildren(
    el("span", { class: "mode-tag live", text: "Live · NLTK in Pyodide" }),
    head,
    alert,
    el("h4", { text: "Sentences (sent_tokenize + VADER)" }), sentT,
    el("h4", { text: "Entities (spaCy-exported gazetteer + NLTK MWETokenizer — no spaCy in the browser)" }),
    r.entities.length ? entT : el("p", { class: "small muted", text: "No gazetteer items found." }),
    el("h4", { text: "Issue keywords" }),
    el("p", {}, r.issues.length ? r.issues.map((i) => el("span", { class: "badge neg", text: `${pretty(i.id)}: “${i.text}”` })).flatMap((b) => [b, " "]) : el("span", { class: "small muted", text: "None found." })),
    el("h4", { text: "Keywords (stopwords removed, negations kept)" }),
    el("div", { class: "token-list" }, r.keywords.map((k) => el("span", { text: `${k.term} ×${k.count}` }))),
    el("h4", { text: "OR lexicon words" }), lexHits.length ? lexT : (r.lexicon_note ? "" : el("p", { class: "small muted", text: "No OR-lexicon words in this text." })), lexNote,
    el("details", {}, el("summary", { text: `All ${r.n_tokens} tokens (normalized: ${r.normalized})` }), el("div", { class: "token-list" }, r.tokens.map((t) => el("span", { text: t })))),
  );
  out.hidden = false;
  $("#live-empty").hidden = true;
}

function setupLive() {
  const run = $("#live-run");
  $("#live-form").addEventListener("submit", async () => {
    const text = $("#live-text").value.trim();
    if (!text) { setStatus("Type a comment first.", "error"); return; }
    run.disabled = true;
    try {
      await startWorker();
      setStatus("Analyzing…");
      const t0 = performance.now();
      const result = await analyzeLive(text);
      renderLive(result);
      setStatus(`Done in ${Math.round(performance.now() - t0)} ms (live NLTK in your browser).`, "ok");
    } catch (err) {
      setStatus(`Live analysis failed: ${err.message}`, "error");
    } finally {
      run.disabled = false;
    }
  });
  document.querySelectorAll("[data-example]").forEach((b) => b.addEventListener("click", () => { $("#live-text").value = b.dataset.example; $("#live-text").focus(); }));
  $("#live-text").addEventListener("focus", () => { startWorker()?.catch(() => {}); }, { once: true });
}

// ---------------------------------------------------------------- boot
async function main() {
  setupTheme();
  setupLive();
  try {
    state.data = await loadData();
  } catch (err) {
    $("#filter-status").textContent = `Could not load the build-time data (${err.message}). Run the build first: python3 pipeline/build_site_data.py`;
    $("#filter-status").classList.add("error");
    return;
  }
  const s = state.data.summary;
  const m = s.data_sources.maude;
  $("#data-notice-text").textContent = s.is_synthetic_only
    ? `All ${s.n_comments.toLocaleString()} comments are synthetic demonstration data (seeded templates, fictional manufacturers). They do not describe any real product, person or patient. ${m.note}`
    : `${s.data_sources.synthetic.n} synthetic comments plus ${m.n} real FDA MAUDE reports (${m.snapshot}). MAUDE reports are unverified; counts are shares of reports only.`;
  $("#build-meta").textContent = `Built ${s.generated_at} with NLTK ${s.versions.nltk}, spaCy ${s.versions.spacy} (${s.versions.model}) in ${s.timings_seconds.total} s.`;
  $("#footer-versions").textContent = `NLTK ${s.versions.nltk} · spaCy ${s.versions.spacy} · Pyodide ${s.versions.pyodide} · Chart.js ${s.versions.chartjs}`;
  setupFilters();
  setupExplorer();
  ["#seg-dim", "#terms-mode"].forEach((id) => $(id).addEventListener("change", () => renderCharts(filtered())));
  ["#coll-n", "#coll-measure"].forEach((id) => $(id).addEventListener("change", renderColls));
  renderLinguistics();
  renderConcordance();
  renderEvaluation();
  renderAll();
  if (!window.Chart) $("#filter-status").textContent += " Charts could not load (Chart.js CDN unreachable); data tables are still available.";
}

main();
