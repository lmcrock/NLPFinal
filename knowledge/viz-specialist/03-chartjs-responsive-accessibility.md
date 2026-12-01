# Chart.js: responsive sizing and accessibility

Sources:
- https://www.chartjs.org/docs/latest/configuration/responsive.html
- https://www.chartjs.org/docs/latest/general/accessibility.html
- https://www.chartjs.org/docs/latest/developers/api.html (`.resize()`)

Retrieved: 2026-12-01 (Chart.js v4 docs; current release 4.6.2)

## Why the canvas needs a container

- "the canvas *render* size (`canvas.width` and `.height`) can **not** be expressed with relative values, contrary to the *display* size".
- The docs list these as broken:
  - `<canvas height="40vh" width="80vw">` (invalid, the canvas doesn't resize)
  - `<canvas style="height:40vh; width:80vw">` (resizes but "becomes blurry")
  - `<canvas style="margin: 0 auto;">` ("continually shrinks")
- "Chart.js uses its parent container to update the canvas render and display sizes. However, this method requires the
  container to be **relatively positioned** and **dedicated to the chart canvas only**."

```html
<div class="chart-container" style="position: relative; height:40vh; width:80vw">
  <canvas id="chart"></canvas>
</div>
```

## Options (namespace `options`)

| Option | Default | Note |
|---|---|---|
| `responsive` | `true` | Resizes the canvas when its container does |
| `maintainAspectRatio` | `true` | Keeps the original width/height ratio |
| `aspectRatio` | `1` (doughnut, pie, polarArea, radar) or `2` (others) | "ignored if the height is explicitly defined either as attribute or via the style" |
| `onResize` | `null` | `(chart, newSize)` |
| `resizeDelay` | `0` | Debounce in ms |

- If you resize the chart in code through its container height, "the `maintainAspectRatio` option must also be set to `false`."
- Flexbox and grid: "you must set the flex / grid child element to have a `min-width` of `0`" (issue 4156). Without it the layout overflows.
- Printing: charts do not resize automatically for print. Call `chart.resize()` in `beforeprint`, or pass an explicit size, then call `resize()` again in `afterprint`.

## Phone-width pattern

At aspectRatio 2, a 360 px wide phone gets a 180 px tall chart, which is too short for 10 or more horizontal bars.
For lists, size the height from the data:

```css
.chart-box { position: relative; width: 100%; min-width: 0; }
```
```js
box.style.height = Math.max(200, labels.length * 28 + 60) + 'px';   // ~28px per bar row
new Chart(canvas, { type:'bar', data, options:{ indexAxis:'y', maintainAspectRatio:false } });
```

(The 28 px per row figure is a project heuristic, not from the docs.)

## Accessibility (official guidance)

- "Chart.js charts are rendered on user provided `canvas` elements. Thus, it is up to the user to create the `canvas` element
  in a way that is accessible. The `canvas` element … will render on screen but the `canvas` content will not be accessible
  to screen readers."
- "With `canvas`, the accessibility has to be added with ARIA attributes on the `canvas` element or added using internal
  fallback content placed within the opening and closing canvas tags."
- Good examples from the docs:
  - `<canvas id="goodCanvas1" width="400" height="100" aria-label="Hello ARIA World" role="img"></canvas>`
  - `<canvas id="okCanvas2" width="400" height="100"><p>Hello Fallback World</p></canvas>`
- Bad examples from the docs: a canvas with no name or role, and fallback text like "Your browser does not support the canvas element."
- The docs point to http://pauljadam.com/demos/canvas.html for more examples (not read here).

```html
<figure>
  <figcaption id="ent-cap">Mean VADER compound by instrument (FDA MAUDE, n = 1,240 reports)</figcaption>
  <div class="chart-box">
    <canvas id="entChart" role="img" aria-labelledby="ent-cap"
            aria-describedby="ent-summary"></canvas>
  </div>
  <p id="ent-summary">Most negative: stapler (-0.42, n=310)…</p>
  <details><summary>Data table</summary><table>…</table></details>
</figure>
```

`aria-labelledby` and `aria-describedby` are standard ARIA. The docs only show `aria-label` plus `role="img"`.

## Gotchas

- Never set CSS width or height on the `<canvas>` itself. Size the dedicated wrapper instead.
- One wrapper per canvas. Do not put the legend HTML, the caption or the table inside the wrapper the chart measures.
- `role="img"` makes the canvas a single image, so screen readers cannot reach individual bars or tooltips.
  A short label plus a real HTML data table (or a summary sentence) is the dependable fallback.
- Tooltips only appear on hover or tap. Important values such as n and the mean must also be in the text or table.
- Generate `aria-label` and captions from the same JSON as the chart, so they never drift apart.

## Applying this in OR Insight

- Every chart goes in a `figure > .chart-box(position:relative; min-width:0) > canvas[role=img][aria-label]`, with a visible caption.
- Use `maintainAspectRatio:false` with a height that depends on the data for horizontal-bar lists. Check the layout at 360 px wide.
- Give every chart a `<details>` data table (entity, mean compound, n, source), built from the same JSON.
- If the grid is CSS grid or flex, give each card `min-width:0`.
