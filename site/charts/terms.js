// Top keywords from NLTK FreqDist / ConditionalFreqDist (pre-computed at build time).
import { draw, table, hbarOptions } from "./common.js";
import { palette } from "./palette.js";

export function renderTerms(canvas, tableEl, rows, caption) {
  const p = palette();
  const top = rows.slice(0, 20);
  draw(canvas, {
    type: "bar",
    data: { labels: top.map((r) => r.term.replace(/_/g, " ")), datasets: [{ label: "Count", data: top.map((r) => r.count), backgroundColor: p.accent, borderRadius: 3 }] },
    options: hbarOptions({ xTitle: "Token count", min: 0, tooltip: { label: (ctx) => `${top[ctx.dataIndex].count} occurrences` } }),
  }, `Bar chart of the top ${top.length} keywords (${caption}).`);
  table(tableEl, ["Term", "Count"], rows.map((r) => [r.term, r.count]), [1]);
}
