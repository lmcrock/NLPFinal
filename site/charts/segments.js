// Mean compound by segment (role / service line / category): diverging bar with n in labels.
import { draw, table, hbarOptions, fmt } from "./common.js";
import { palette, sentimentColor } from "./palette.js";

const pretty = (s) => String(s).replace(/_/g, " ");

export function renderSegments(canvas, tableEl, rows, dimLabel) {
  const p = palette();
  draw(canvas, {
    type: "bar",
    data: {
      labels: rows.map((r) => `${pretty(r.key)} (n=${r.n}${r.n < 3 ? ", low n" : ""})`),
      datasets: [{ label: "Mean compound", data: rows.map((r) => +r.mean.toFixed(3)), backgroundColor: rows.map((r) => sentimentColor(r.mean, p)), borderRadius: 3, borderColor: p.text, borderWidth: rows.map((r) => (Math.abs(r.mean) < 0.05 ? 1.5 : 0)) }],
    },
    options: hbarOptions({
      xTitle: "Mean VADER compound", min: -1, max: 1,
      tooltip: { label: (ctx) => `Mean ${fmt(rows[ctx.dataIndex].mean)} · n=${rows[ctx.dataIndex].n}` },
    }),
  }, `Bar chart of mean sentiment by ${dimLabel} for ${rows.length} groups.`);
  table(tableEl, [dimLabel, "n", "Mean compound"], rows.map((r) => [pretty(r.key), r.n, fmt(r.mean)]), [1, 2]);
}
