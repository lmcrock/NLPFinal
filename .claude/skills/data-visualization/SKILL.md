---
name: data-visualization
description: "Designing and implementing OR Insight's dashboard charts (Chart.js) for entity sentiment, manufacturers, issues, terms, collocations and evaluation. Use when choosing chart types, colors, labels, or writing chart code."
metadata:
  primary-owners: ["viz-specialist"]
  working-knowledge: ["frontend-engineer"]
---

# Charts for OR Insight

**Primary owner(s):** viz-specialist · **Also used by:** frontend-engineer

## Rules
- Chart.js from a pinned jsDelivr URL. One module per chart in `site/charts/`.
- Chart choices: horizontal bars for ranked items/terms/collocations (labels readable on phones); diverging bar (−1…+1) for mean VADER compound; stacked 100% bars for pos/neu/neg share; line only for time trends with ≥ 6 points; avoid pies/doughnuts for > 3 categories.
- Sentiment colors: diverging, colorblind-safe, centered on 0 (neutral grey); never red/green only — add labels/patterns.
- Always show `n` (mentions) in labels or tooltips; hide items with n < 3 or flag them "low n".
- Source split (MAUDE vs synthetic) via toggle or side-by-side; synthetic is visually marked.
- MAUDE wording: "share of reports", never "failure rate" (skill `data-ethics-privacy`).
- Each chart: title stating the takeaway, axis titles, `role="img"` + `aria-label` on the canvas, and a data table fallback.

## References
`knowledge/viz-specialist/`.
