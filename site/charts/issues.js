// Issue counts: horizontal bar, number of comments mentioning each issue type.
import { draw, table, hbarOptions, fmt, pct } from "./common.js";
import { palette } from "./palette.js";

export function renderIssues(canvas, tableEl, rows, { onSelect, total } = {}) {
  const p = palette();
  draw(canvas, {
    type: "bar",
    data: {
      labels: rows.map((r) => r.name),
      datasets: [{ label: "Comments", data: rows.map((r) => r.count), backgroundColor: p.neg, borderRadius: 3 }],
    },
    options: hbarOptions({
      xTitle: "Comments mentioning the issue",
      min: 0,
      onClick: (_e, els) => { if (els.length && onSelect) onSelect(rows[els[0].index]); },
      tooltip: {
        label: (ctx) => {
          const r = rows[ctx.dataIndex];
          return [`${r.count} comments (${pct(r.share)} of ${total} shown)`, `Mean comment compound ${fmt(r.mean)}`];
        },
      },
    }),
  }, rows.length ? `Bar chart of ${rows.length} issue types. Most frequent: ${rows[0].name} in ${rows[0].count} comments.` : "No issues in the current selection.");
  table(tableEl, ["Issue", "Comments", "Share of shown comments", "Mean compound"],
    rows.map((r) => [r.name, r.count, pct(r.share), fmt(r.mean)]), [1, 2, 3]);
}
