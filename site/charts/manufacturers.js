// Fictional manufacturers: share of their comments labeled negative (with n). Never a "rate" of device problems.
import { draw, table, hbarOptions, pct, fmt } from "./common.js";
import { palette } from "./palette.js";

export function renderManufacturers(canvas, tableEl, rows) {
  const p = palette();
  draw(canvas, {
    type: "bar",
    data: {
      labels: rows.map((r) => `${r.name} (n=${r.n}${r.n < 3 ? ", low n" : ""})`),
      datasets: [{ label: "Share of comments labeled negative", data: rows.map((r) => +(100 * r.share_negative).toFixed(1)), backgroundColor: p.syn, borderRadius: 3 }],
    },
    options: hbarOptions({
      xTitle: "Share of the manufacturer's comments labeled negative (%)", min: 0, max: 100,
      tooltip: { label: (ctx) => { const r = rows[ctx.dataIndex]; return [`${pct(r.share_negative)} of ${r.n} comments negative`, `Mean compound ${fmt(r.mean)}`, "Fictional manufacturer · synthetic data"]; } },
    }),
  }, `Bar chart: share of negative comments for ${rows.length} fictional manufacturers in synthetic data.`);
  table(tableEl, ["Manufacturer (fictional)", "Comments (n)", "Negative", "Share negative", "Mean compound"],
    rows.map((r) => [r.name, r.n, r.neg, pct(r.share_negative), fmt(r.mean)]), [1, 2, 3, 4]);
}
