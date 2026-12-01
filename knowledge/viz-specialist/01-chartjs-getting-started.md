# Chart.js: getting started, install, update, destroy

Sources:
- https://www.chartjs.org/docs/latest/getting-started/
- https://www.chartjs.org/docs/latest/getting-started/installation.html
- https://www.chartjs.org/docs/latest/developers/updates.html
- https://www.chartjs.org/docs/latest/developers/api.html
- https://www.jsdelivr.com/package/npm/chart.js (version check)

Retrieved: 2026-12-01

## Version

- **Current release seen on jsDelivr: Chart.js 4.6.2** (MIT). Previous: 4.6.1, 4.5.1, 4.5.0, 4.4.x.
  Current major version is **4** ("All the links point to the new version 4 of the lib" — package README).
- The `docs/latest/` pages are the v4 docs. Older docs live at versioned URLs, e.g. `https://www.chartjs.org/docs/2.9.4/`.
- The docs page does not print a version number itself; 4.6.2 comes from the jsDelivr package page.

## Install (CDN)

The installation page lists npm (`npm install chart.js`), CDNJS (https://cdnjs.com/libraries/Chart.js),
jsDelivr (https://www.jsdelivr.com/package/npm/chart.js?path=dist) and GitHub. About GitHub it says:
"Chart.js no longer comes with prebuilt release versions", so you would have to build it yourself. Use a CDN.

The official example uses an **unpinned** URL, which always loads the latest version:

```html
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
```

The pinned UMD build that jsDelivr offers (this exposes the global `Chart`):

```html
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.6.2/dist/chart.umd.min.js"></script>
```

jsDelivr also offers "Copy HTML + SRI" for this file. I did not record the SRI hash, so generate it
from the pinned file and add `integrity="sha384-..." crossorigin="anonymous"`.

## Create a chart

The docs recommend a canvas inside its own container: "It's recommended to give the chart its own
container for responsiveness."

```html
<div><canvas id="myChart"></canvas></div>
<script>
  const ctx = document.getElementById('myChart');
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['Red', 'Blue', 'Yellow'],
      datasets: [{ label: '# of Votes', data: [12, 19, 3], borderWidth: 1 }]
    },
    options: { scales: { y: { beginAtZero: true } } }
  });
</script>
```

- The config has three parts: `type`, `data` (`labels` plus a `datasets[]` array, where each dataset has `label` and `data`), and `options`.
- `new Chart(...)` accepts the canvas element (as in the example). The `getChart` docs also accept a canvas id string, a `CanvasRenderingContext2D` or a DOM element as the key.
- A dataset's `label` is what appears in the legend and tooltips.

## Updating charts

- "When the chart data or options are changed, Chart.js will animate to the new data values and options."
- To change data, mutate `chart.data.labels` and `chart.data.datasets[i].data` (push or pop), then call `chart.update()`.
- To change options:
  - "If the options are mutated in place, other option properties would be preserved, including those calculated by Chart.js."
  - "If created as a new object, it would be like creating a new chart with the options - old options would be discarded."
- Scales: "Variables referencing any one from `chart.scales` would be lost after updating scales with a new `id` or the changed `type`."
- To skip the animation, call `chart.update('none')`.
- `.update(mode?)`: the mode can be `'active' | 'hide' | 'reset' | 'resize' | 'show' | 'none'`, or a function `ctx => mode` that chooses a mode per dataset.

```js
function setData(chart, labels, values) {
  chart.data.labels = labels;
  chart.data.datasets[0].data = values;
  chart.update();            // or chart.update('none') to skip animation
}
```

## Destroy and lookup

- `.destroy()`: "This will clean up any references stored to the chart object within Chart.js, along with
  any associated event listeners attached by Chart.js. **This must be called before the canvas is reused for a new chart.**"
- `Chart.getChart(key)` returns the existing instance, or `undefined`. The key can be a canvas id string, a 2D context or a DOM element.
- `.resize(width?, height?)` with no arguments makes the chart fill its container. It returns `this`.
- `.toBase64Image(type?, quality?)` returns a PNG data URL by default. You can use it for a "download chart" button.

```js
function renderChart(canvasId, config) {
  Chart.getChart(canvasId)?.destroy();   // safe re-render (e.g. when the source filter changes)
  return new Chart(document.getElementById(canvasId), config);
}
```

## Gotchas

- An unpinned `cdn.jsdelivr.net/npm/chart.js` URL can move to a new major version without warning. Always pin `@4.6.2`.
- Creating a second `new Chart` on a canvas that already has a chart, without destroying the first, causes an error.
  Destroy the old chart first, or update the existing one.
- If you replace the whole `chart.options` object, every option you set earlier is lost. Mutating in place keeps them.
- In v4 the global from the UMD build is `Chart`. ESM and bundler imports work differently (see the "Integration" page, not read here).
- The tree-shaking and registration rules for ESM imports were **not verified here**. The UMD build registers all controllers.

## Applying this in OR Insight

- Load `https://cdn.jsdelivr.net/npm/chart.js@4.6.2/dist/chart.umd.min.js` once, with an SRI hash. Do not use a bare `chart.js` URL.
- Build all charts through one helper like `renderChart(id, config)` that calls `Chart.getChart(id)?.destroy()` first.
  This lets the MAUDE / synthetic / all source filter re-render charts safely.
- For small data changes (the filter toggling between precomputed arrays), mutate the data in place and call `chart.update()`.
  Use `update('none')` if users have asked for reduced motion.
- Keep the config objects data-driven: map the JSON from `entities.json` and `manufacturers.json` to `labels` and `datasets`, with no hard-coded values.
