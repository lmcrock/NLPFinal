# Visualization specialist: knowledge notes

Reference notes for the OR Insight visualization specialist (charts, colors, legends, displaCy embedding, eval panel).
See docs/expert-roster.md §7 and docs/04-netlify-architecture.md §6 (JSON contract). Retrieved: 2026-12-01.

Chart.js version recorded: **4.6.2** (current major v4). Pin
`https://cdn.jsdelivr.net/npm/chart.js@4.6.2/dist/chart.umd.min.js`.

## Read order

1. [05-honest-data-display.md](05-honest-data-display.md): FDA MAUDE caveats ("share of reports", no rates, n). Read this first; it limits every label.
2. [01-chartjs-getting-started.md](01-chartjs-getting-started.md): pinned CDN, `new Chart`, update, destroy.
3. [02-chartjs-chart-types.md](02-chartjs-chart-types.md): horizontal and stacked bars, line, doughnut caveats, tooltip, legend, axes.
4. [03-chartjs-responsive-accessibility.md](03-chartjs-responsive-accessibility.md): container sizing, phone width, `role="img"`, fallback.
5. [04-color-and-contrast.md](04-color-and-contrast.md): WCAG 1.4.3 / 1.4.11 / 1.4.1 and the ColorBrewer diverging palette (RdBu) for compound.
6. [06-displacy-embedding.md](06-displacy-embedding.md): displaCy markup, options and safe embedding.

## Sources

- Chart.js: https://www.chartjs.org/docs/latest/getting-started/ ,
  https://www.chartjs.org/docs/latest/getting-started/installation.html ,
  https://www.chartjs.org/docs/latest/developers/updates.html ,
  https://www.chartjs.org/docs/latest/developers/api.html ,
  https://www.chartjs.org/docs/latest/charts/bar.html ,
  https://www.chartjs.org/docs/latest/charts/line.html ,
  https://www.chartjs.org/docs/latest/charts/doughnut.html ,
  https://www.chartjs.org/docs/latest/configuration/tooltip.html ,
  https://www.chartjs.org/docs/latest/configuration/legend.html ,
  https://www.chartjs.org/docs/latest/axes/cartesian/ ,
  https://www.chartjs.org/docs/latest/configuration/responsive.html ,
  https://www.chartjs.org/docs/latest/general/accessibility.html
- jsDelivr: https://www.jsdelivr.com/package/npm/chart.js
- W3C WCAG 2.2: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html ,
  https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html ,
  https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html ,
  https://www.w3.org/WAI/WCAG22/Techniques/general/G111
- ColorBrewer: https://colorbrewer2.org/learnmore/schemes_full.html , https://colorbrewer2.org/colorbrewer_schemes.js
- FDA: https://www.fda.gov/medical-devices/mandatory-reporting-requirements-manufacturers-importers-and-device-user-facilities/about-manufacturer-and-user-facility-device-experience-maude-database
- spaCy: https://spacy.io/usage/visualizers , https://spacy.io/api/top-level#displacy ,
  https://raw.githubusercontent.com/explosion/spaCy/master/spacy/displacy/templates.py ,
  https://raw.githubusercontent.com/explosion/spaCy/master/spacy/displacy/render.py
- MDN: https://developer.mozilla.org/en-US/docs/Web/API/Element/innerHTML

## Open / unverified items

- The SRI hash for the pinned Chart.js file has not been recorded. Generate it when wiring up the page.
- Chart.js ESM/bundler registration, time-scale adapters and error-bar plugins have not been read.
- The ColorBrewer `blind` flag meaning is inferred: the JS file has no comment, but it matches the site's colorblind-safe filter.
- Whether displaCy escapes labels and titles was not checked. The displaCy fallback color for unknown labels is believed to be `#ddd` (unverified).
- The guidance on uncertainty and minimum n in note 05 is a project convention, not from FDA.
