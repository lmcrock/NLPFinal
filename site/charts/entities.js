// Entity sentiment: diverging horizontal bar of mean aspect compound per canonical item.
import { draw, table, hbarOptions, fmt } from "./common.js";
import { palette, sentimentColor } from "./palette.js";

export function renderEntities(canvas, tableEl, rows, { onSelect, limit = 15 } = {}) {
  const p = palette();
  const shown = rows.filter((r) => r.mentions >= 3).slice(0, limit);
  const lowN = rows.filter((r) => r.mentions < 3).length;
  const labels = shown.map((r) => `${r.name} (n=${r.mentions})`);
  const top = shown[0];
  const worst = [...shown].sort((a, b) => a.mean - b.mean)[0];
  draw(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Mean compound",
        data: shown.map((r) => Number(r.mean.toFixed(3))),
        backgroundColor: shown.map((r) => sentimentColor(r.mean, p)),
        borderRadius: 3,
        borderColor: p.text,
        borderWidth: shown.map((r) => (Math.abs(r.mean) < 0.05 ? 1.5 : 0)),
      }],
    },
    options: hbarOptions({
      xTitle: "Mean VADER compound (− negative · + positive)",
      min: -1, max: 1,
      onClick: (_e, els) => { if (els.length && onSelect) onSelect(shown[els[0].index]); },
      tooltip: {
        label: (ctx) => {
          const r = shown[ctx.dataIndex];
          return [`Mean compound ${fmt(r.mean)}`, `${r.mentions} comments · ${r.n_aspects} aspect scores`,
            `${r.neg} negative / ${r.pos} positive opinions`, r.top_issue ? `Top issue: ${r.top_issue}` : ""].filter(Boolean);
        },
      },
    }),
  }, shown.length
    ? `Horizontal bar chart of mean sentiment for ${shown.length} items. Most mentioned: ${top.name} (${top.mentions} comments, ${fmt(top.mean)}). Most negative: ${worst.name} (${fmt(worst.mean)}).`
    : "No items match the current filters.");
  table(tableEl, ["Item", "Label", "Comments (n)", "Aspect scores", "Mean compound", "Negative", "Positive"],
    rows.map((r) => [r.name + (r.mentions < 3 ? " (low n)" : ""), r.label, r.mentions, r.n_aspects, fmt(r.mean), r.neg, r.pos]), [2, 3, 4, 5, 6]);
  return { shown: shown.length, hiddenLowN: lowN };
}
