// Client-side aggregation of the build-time per-comment results (owner: viz-specialist / Iris).
// The NLP already ran at build time; these functions only count/average the stored results so the
// charts can respond to the source / category / role / service-line filters.

const mean = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);
const ITEM_LABELS = new Set(["INSTRUMENT", "SUPPLY", "EQUIPMENT"]);

export function filterComments(comments, f) {
  return comments.filter((c) =>
    (!f.source || c.source === f.source) &&
    (!f.category || c.category === f.category) &&
    (!f.role || c.role === f.role) &&
    (!f.service_line || c.service_line === f.service_line));
}

export function sentimentCounts(comments) {
  const out = { positive: 0, neutral: 0, negative: 0 };
  comments.forEach((c) => { out[c.label] += 1; });
  return out;
}

export function sentimentByCategory(comments) {
  const groups = {};
  comments.forEach((c) => {
    const g = (groups[c.category] ??= { positive: 0, neutral: 0, negative: 0, n: 0 });
    g[c.label] += 1; g.n += 1;
  });
  return Object.entries(groups).sort((a, b) => b[1].n - a[1].n);
}

export function entitySentiment(comments, catalog) {
  const agg = new Map();
  comments.forEach((c) => {
    const seen = new Set();
    c.aspects.forEach((a) => {
      if (!a.entity_id || !ITEM_LABELS.has(a.label)) return;
      const e = agg.get(a.entity_id) ?? { id: a.entity_id, label: a.label, scores: [], comments: 0, issues: {} };
      e.scores.push(a.score);
      if (!seen.has(a.entity_id)) {
        e.comments += 1; seen.add(a.entity_id);
        c.issues.forEach((i) => { e.issues[i] = (e.issues[i] || 0) + 1; });
      }
      agg.set(a.entity_id, e);
    });
  });
  return [...agg.values()].map((e) => ({
    id: e.id,
    label: e.label,
    name: catalog?.items?.[e.id]?.name ?? e.id,
    mentions: e.comments,
    n_aspects: e.scores.length,
    mean: mean(e.scores),
    neg: e.scores.filter((s) => s <= -0.05).length,
    pos: e.scores.filter((s) => s >= 0.05).length,
    top_issue: Object.entries(e.issues).sort((a, b) => b[1] - a[1])[0]?.[0] ?? null,
  })).sort((a, b) => b.mentions - a.mentions || a.id.localeCompare(b.id));
}

export function issueCounts(comments, catalog) {
  const agg = {};
  comments.forEach((c) => c.issues.forEach((i) => {
    const e = (agg[i] ??= { id: i, count: 0, scores: [] });
    e.count += 1; e.scores.push(c.compound);
  }));
  return Object.values(agg).map((e) => ({
    ...e, name: catalog?.issues?.[e.id]?.name ?? e.id, mean: mean(e.scores),
    share: comments.length ? e.count / comments.length : 0,
  })).sort((a, b) => b.count - a.count || a.id.localeCompare(b.id));
}

export function makerStats(comments) {
  const agg = {};
  comments.forEach((c) => {
    if (!c.manufacturer) return;
    const e = (agg[c.manufacturer] ??= { name: c.manufacturer, n: 0, neg: 0, scores: [] });
    e.n += 1; e.scores.push(c.compound); if (c.label === "negative") e.neg += 1;
  });
  return Object.values(agg).map((e) => ({ ...e, share_negative: e.n ? e.neg / e.n : 0, mean: mean(e.scores) }))
    .sort((a, b) => b.share_negative - a.share_negative || a.name.localeCompare(b.name));
}

export function segmentMeans(comments, dim) {
  const agg = {};
  comments.forEach((c) => {
    const k = c[dim] ?? "n/a";
    (agg[k] ??= []).push(c.compound);
  });
  return Object.entries(agg).map(([k, xs]) => ({ key: k, n: xs.length, mean: mean(xs) }))
    .sort((a, b) => a.mean - b.mean);
}
