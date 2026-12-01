# Chart.js: chart types (bar, line, doughnut), tooltips, legend, axes

Sources:
- https://www.chartjs.org/docs/latest/charts/bar.html
- https://www.chartjs.org/docs/latest/charts/line.html
- https://www.chartjs.org/docs/latest/charts/doughnut.html
- https://www.chartjs.org/docs/latest/configuration/tooltip.html
- https://www.chartjs.org/docs/latest/configuration/legend.html
- https://www.chartjs.org/docs/latest/axes/cartesian/

Retrieved: 2026-12-01 (Chart.js v4 docs; current release 4.6.2)

## Bar

- Horizontal bars: "set the `indexAxis` property in the options object to `'y'`. The default for this property is `'x'`."
  Use horizontal bars when the category labels are long, such as instrument names on a phone screen.
- Stacked bars: set `scales.x.stacked = true` and `scales.y.stacked = true`.
  The docs say they "can be used to show how one data series is made up of a number of smaller pieces."
- Dataset options (default in brackets): `backgroundColor` ['rgba(0, 0, 0, 0.1)'], `borderColor` [same], `borderWidth` [0],
  `barPercentage` [0.9], `categoryPercentage` [0.8], `maxBarThickness`, `minBarLength`, `base`, `skipNull`.
  `backgroundColor` is scriptable and indexable, so you can pass one color per bar or a function.

```js
// Horizontal stacked: pos / neu / neg counts per entity
{ type: 'bar',
  data: { labels: entityNames,
          datasets: [ {label:'Negative', data:neg}, {label:'Neutral', data:neu}, {label:'Positive', data:pos} ] },
  options: { indexAxis: 'y', scales: { x: { stacked: true }, y: { stacked: true } } } }
```

- Diverging bar for VADER compound (one dataset with values from -1 to 1): use `backgroundColor: ctx => ctx.raw < 0 ? NEG : POS`.
  This scriptable-function form follows from the options being "Scriptable: Yes" in the table. The context field `raw` was
  **not verified on these pages**; `ctx.parsed.x` (or `.y`) is the documented tooltip form.

## Line (trends)

- "Often, it is used to show trend data, or the comparison of two data sets."
- Defaults: `tension` 0 (straight lines), `fill` false, `borderWidth` 3, `pointRadius` 3, `pointHoverRadius` 4,
  `pointStyle` 'circle', `showLine` true, `spanGaps` undefined, `stepped` false, `cubicInterpolationMode` 'default'.
- `spanGaps`: "If false, points with `null` data will create a break in the line." Keep breaks for months with no data.
  Do not draw a line across a gap.
- `cubicInterpolationMode: 'monotone'` "preserves monotonicity … and ensures local extremums (if any) stay at input data points".
  If you use curves, use this mode, so the curve does not invent peaks that are not in the data.
- `segment` gives scriptable styles for each segment, for example a dashed line where data is missing. You need `spanGaps` turned on to style gaps.
- `pointStyle` is per dataset. Giving each line its own point shape helps the reader without relying on color (see note 04).
- Stacked area: set `scales.y.stacked: true` together with `fill`.

## Doughnut / pie caveats

- "the arc of each segment shows the proportional value of each piece of data." Pie and doughnut are the same class.
  The only difference is `cutout`: 0 for pie and `'50%'` for doughnut.
- The default `aspectRatio` for doughnut/pie is 1 (square), compared with 2 for other types (see note 03).
- Use these charts only for parts of one whole: few categories that are mutually exclusive and add up to 100%.
  An example is the MAUDE vs synthetic record count.
  They are a poor choice for sentiment by entity, for comparing manufacturers, or for anything that does not add up to a total.
  This last point is design guidance, not a statement from the Chart.js docs.
- WCAG 1.4.11 says pie slices need 3:1 contrast against each other unless labels *and* values are shown (note 04).
  In practice, a doughnut needs a data table or values written on the chart.

## Tooltip (`options.plugins.tooltip`)

- `enabled` true, `mode` = `interaction.mode`, `intersect` = `interaction.intersect`, `position` 'average', `displayColors` true.
- Callbacks: `title(items[])`, `label(item)`, `afterLabel(item)`, `footer(items[])`.
  Each returns a string or an array of strings, and an array produces several lines.
- The documented label callback reads `context.dataset.label` and `context.parsed.y`, and formats the number with `Intl.NumberFormat`.

```js
plugins: { tooltip: { callbacks: {
  label: c => `${c.dataset.label}: ${c.parsed.x.toFixed(2)}`,           // horizontal bar → parsed.x
  afterLabel: c => `n = ${nByIndex[c.dataIndex]} reports`                 // always show sample size
}}}
```

## Legend (`options.plugins.legend`)

- `display` true, `position` 'top', `align` 'center', `reverse` false, `fullSize` true, `maxHeight` and `maxWidth` in px.
- `labels.boxWidth` 40, `labels.usePointStyle` false, `labels.filter(item, data)`, `labels.generateLabels`.
- Clicking a legend item toggles that dataset by default (`ci.hide(index)` / `ci.show(index)`).
  If a hidden dataset could mislead the reader, override `onClick` or make the hidden state obvious.

## Cartesian axes (`options.scales.<id>`)

- Types: `linear`, `logarithmic`, `category`, `time`, `timeseries`.
- `stacked` false. `offset` false, except "set to `true` for a bar chart by default". `title` is an object, e.g. `{display:true, text:'Mean VADER compound'}`.
- Ticks: `autoSkip` true (it hides labels that do not fit), `maxRotation` 50, and `callback` to format tick text.
- Range options: `min` and `max` override the data range; `suggestedMin` and `suggestedMax` only adjust it.
  Fix the compound axis to `min:-1, max:1`, so 0 is always in the middle.
- The time scale needs a date adapter. This was **not verified here** (see the time axis docs before using it).

## Gotchas

- With `indexAxis:'y'` the value axis becomes **x**. Put stacking, min/max and title on the right scale, and read `parsed.x` in tooltips.
- `autoSkip` silently drops category labels on narrow screens. For entity lists use horizontal bars, which keep every label,
  or set `autoSkip:false` and make the chart taller.
- The default colors are transparent grey (`rgba(0,0,0,0.1)`). Always set colors explicitly.
- Doughnut charts hide differences in magnitude. Do not use them to compare manufacturers.

## Applying this in OR Insight

- Entity and manufacturer sentiment: use a **horizontal bar** of mean compound on a fixed axis with `x.min=-1, x.max=1`,
  and diverging colors that depend on the sign.
- pos/neu/neg breakdown: use a **horizontal stacked bar**. For MAUDE, consider normalizing to share of reports and say so in the axis title.
- Real vs synthetic: use two datasets, or two side-by-side charts. Never merge them into one bar.
  Label the datasets "FDA MAUDE (real)" and "Synthetic staff feedback".
- Tooltips always show `n` (via `afterLabel`). Axis titles use "share of reports", never "failure rate".
- Top terms and collocations: horizontal bars sorted by score, with the metric (frequency, LR, PMI) named in the axis title.
