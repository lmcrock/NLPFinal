// Recurring phrases (NLTK bigram/trigram collocations) with score AND raw count.
import { draw, table, hbarOptions } from "./common.js";
import { palette } from "./palette.js";

export function renderCollocations(canvas, tableEl, rows, measureLabel) {
  const p = palette();
  const top = rows.slice(0, 15);
  draw(canvas, {
    type: "bar",
    data: {
      labels: top.map((r) => `${r.ngram.join(" ").replace(/_/g, " ")} (×${r.count})`),
      datasets: [{ label: measureLabel, data: top.map((r) => r.score), backgroundColor: p.neg, borderRadius: 3 }],
    },
    options: hbarOptions({
      xTitle: `${measureLabel} score`, min: 0,
      tooltip: { label: (ctx) => { const r = top[ctx.dataIndex]; return [`${measureLabel}: ${r.score}`, `Occurs ${r.count} times in ${r.n_docs} negative comments`]; } },
    }),
  }, top.length ? `Bar chart of ${top.length} recurring phrases ranked by ${measureLabel}. Top: "${top[0].ngram.join(" ")}" (${top[0].count} times).` : "No collocations for this selection.");
  table(tableEl, ["Phrase", "Count", measureLabel], rows.map((r) => [r.ngram.join(" "), r.count, r.score]), [1, 2]);
}
