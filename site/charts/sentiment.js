// Sentiment mix: 100% stacked horizontal bars per category (positive / neutral / negative).
import { draw, table, pct } from "./common.js";
import { palette } from "./palette.js";

export function renderSentiment(canvas, tableEl, groups) {
  const p = palette();
  const labels = groups.map(([k, g]) => `${k} (n=${g.n})`);
  const share = (key) => groups.map(([, g]) => (g.n ? +(100 * g[key] / g.n).toFixed(1) : 0));
  draw(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Negative", data: share("negative"), backgroundColor: p.neg, borderColor: p.surface, borderWidth: 1 },
        { label: "Neutral", data: share("neutral"), backgroundColor: p.neu, borderColor: p.surface, borderWidth: 1 },
        { label: "Positive", data: share("positive"), backgroundColor: p.pos, borderColor: p.surface, borderWidth: 1 },
      ],
    },
    options: {
      indexAxis: "y",
      plugins: {
        legend: { position: "bottom", labels: { color: p.text, boxWidth: 14 } },
        tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.x}%` } },
      },
      scales: {
        x: { stacked: true, min: 0, max: 100, title: { display: true, text: "Share of comments (%)", color: p.muted }, ticks: { color: p.muted } },
        y: { stacked: true, grid: { display: false }, ticks: { color: p.text } },
      },
    },
  }, `Stacked bar chart of sentiment share by category for ${groups.length} categories.`);
  table(tableEl, ["Category", "n", "Negative", "Neutral", "Positive"],
    groups.map(([k, g]) => [k, g.n, pct(g.negative / g.n), pct(g.neutral / g.n), pct(g.positive / g.n)]), [1, 2, 3, 4]);
}
