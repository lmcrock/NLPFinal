// Evaluation panel chart: stock VADER vs VADER + OR lexicon (accuracy, macro-F1), team gold vs template-derived.
import { draw, table } from "./common.js";
import { palette } from "./palette.js";

export function renderEval(canvas, tableEl, ev) {
  const p = palette();
  const sets = [];
  if (ev.team_gold) sets.push(["Team gold", ev.vader_stock, ev.vader_tuned, ev.team_gold.n]);
  sets.push(["Template-derived", ev.template_derived.vader_stock, ev.template_derived.vader_tuned, ev.template_derived.n]);
  const labels = sets.flatMap(([name, , , n]) => [`${name} accuracy (n=${n})`, `${name} macro-F1`]);
  draw(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Stock VADER", data: sets.flatMap(([, s]) => [s.accuracy, s.macro_f1]), backgroundColor: p.neu },
        { label: "VADER + OR lexicon", data: sets.flatMap(([, , t]) => [t.accuracy, t.macro_f1]), backgroundColor: p.accent },
      ],
    },
    options: {
      indexAxis: "y",
      plugins: { legend: { position: "bottom", labels: { color: p.text, boxWidth: 14 } } },
      scales: { x: { min: 0, max: 1, title: { display: true, text: "Score (0–1)", color: p.muted } }, y: { grid: { display: false } } },
    },
  }, "Grouped bar chart comparing stock VADER with VADER plus the OR lexicon on accuracy and macro-F1.");
  table(tableEl, ["Label source", "n", "Model", "Accuracy", "Macro-F1"],
    sets.flatMap(([name, s, t, n]) => [[name, n, "Stock VADER", s.accuracy.toFixed(3), s.macro_f1.toFixed(3)], [name, n, "VADER + OR lexicon", t.accuracy.toFixed(3), t.macro_f1.toFixed(3)]]),
    [1, 3, 4]);
}
