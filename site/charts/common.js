// Shared Chart.js helpers (owner: viz-specialist / Iris).
import { palette } from "./palette.js";

const registry = new Map();
const reducedMotion = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

export const fmt = (v, d = 3) => (v > 0 ? "+" : "") + Number(v).toFixed(d);
export const pct = (v) => `${(v * 100).toFixed(1)}%`;

/** Create (or replace) a chart on a canvas. */
export function draw(canvas, config, ariaLabel) {
  if (!canvas || !window.Chart) return null;
  const prev = registry.get(canvas.id);
  if (prev) prev.destroy();
  const p = palette();
  window.Chart.defaults.color = p.text;
  window.Chart.defaults.borderColor = p.grid;
  window.Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  config.options = Object.assign({
    responsive: true,
    maintainAspectRatio: false,
    animation: reducedMotion() ? false : { duration: 300 },
  }, config.options || {});
  const chart = new window.Chart(canvas, config);
  registry.set(canvas.id, chart);
  if (ariaLabel) canvas.setAttribute("aria-label", ariaLabel);
  return chart;
}

/** Accessible data-table fallback. rows: array of arrays; numeric columns right-aligned. */
export function table(container, headers, rows, numericCols = []) {
  if (!container) return;
  const t = document.createElement("table");
  const thead = t.createTHead().insertRow();
  headers.forEach((h, i) => {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = h;
    if (numericCols.includes(i)) th.className = "num";
    thead.appendChild(th);
  });
  const tb = t.createTBody();
  rows.forEach((r) => {
    const tr = tb.insertRow();
    r.forEach((cell, i) => {
      const td = tr.insertCell();
      td.textContent = cell ?? "—";
      if (numericCols.includes(i)) td.className = "num";
    });
  });
  container.replaceChildren(t);
}

/** Horizontal bar base options. */
export function hbarOptions({ xTitle, min, max, onClick, tooltip } = {}) {
  const p = palette();
  return {
    indexAxis: "y",
    onClick,
    onHover: (evt, els) => { if (onClick && evt.native) evt.native.target.style.cursor = els.length ? "pointer" : "default"; },
    plugins: {
      legend: { display: false },
      tooltip: tooltip ? { callbacks: tooltip } : {},
    },
    scales: {
      x: { min, max, title: { display: !!xTitle, text: xTitle, color: p.muted }, grid: { color: p.grid }, ticks: { color: p.muted } },
      y: { grid: { display: false }, ticks: { color: p.text, autoSkip: false, font: { size: 12 } } },
    },
  };
}

export function redrawAll() {
  // Theme change: charts are re-rendered by app.js (colours come from CSS variables).
  for (const c of registry.values()) c.update();
}
