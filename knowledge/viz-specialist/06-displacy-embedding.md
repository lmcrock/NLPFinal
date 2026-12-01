# displaCy: pre-rendered HTML/SVG and safe embedding

Sources:
- https://spacy.io/usage/visualizers
- https://spacy.io/api/top-level#displacy
- https://raw.githubusercontent.com/explosion/spaCy/master/spacy/displacy/templates.py (markup templates, master branch)
- https://raw.githubusercontent.com/explosion/spaCy/master/spacy/displacy/render.py (escaping, ids; master branch)
- https://developer.mozilla.org/en-US/docs/Web/API/Element/innerHTML (security considerations)

Retrieved: 2026-12-01

## API

`displacy.render(docs, style="dep", page=False, minify=False, options={}, manual=False, jupyter=None) -> str`

- `docs`: a Doc, a Span, or a list of them (or dicts if `manual=True`).
- `style`: `"dep"`, `"ent"` or `"span"` (span since v3.3).
- `page`: "Render markup as full HTML page. Defaults to `False`." (`displacy.serve` defaults to `True`.)
- `minify`: gives more compact markup.
- `jupyter`: auto-detected when `None`. **Pass `jupyter=False` in a build script.** The official SVG-export example does this.
- "If you don't need the web server and just want to generate the markup – for example, to export it to a file or serve it
  in a custom way – you can use `displacy.render`… returns a string containing the markup."
- You can pass `list(doc.sents)` to get one visualization per sentence ("Visualizing long texts").
- `doc.user_data["title"]` adds an `<h2>` title.
- `parse_deps`, `parse_ents` and `parse_spans` produce the dict format used with `manual=True`.

## Options

Entity style (`ent`):
- `ents`: the labels to show (`None` means all).
- `colors`: a `{label: css color}` map. It is used as the CSS `background`, so gradients also work.
- `template`: a format string with `{bg}`, `{text}`, `{label}`.
- `kb_url_template` (v3.2.1).
- "Internally, the visualizer knows nothing about available entity types and will render whichever spans and labels it receives."
- Custom labels (e.g. INSTRUMENT, SUPPLY) need `colors`. The built-in defaults only cover the standard NER labels
  (e.g. ORG #7aecec, PRODUCT #bfeeb7). The fallback color for unknown labels was **not verified** (I believe it is light grey, `#ddd`).

Dependency style (`dep`), defaults:
- `compact` False, `color` "#000000", `bg` "#ffffff", `font` "Arial", `offset_x` 50, `collapse_punct` True,
  `collapse_phrases` False, `fine_grained` False, `add_lemma` False, `arrow_stroke` 2.
- `arrow_width` 10 (8 when compact), `arrow_spacing` 20 (12 when compact), `word_spacing` 45, `distance` 175 (150 when compact).

## What the output looks like (`page=False`)

Entity markup (from templates.py; it contains inline styles and **no `<script>`**):

```html
<div class="entities" style="line-height: 2.5; direction: ltr">… text …
  <mark class="entity" style="background: #7aecec; padding: 0.45em 0.6em; margin: 0 0.25em; line-height: 1; border-radius: 0.35em;">
    Ethicon
    <span style="font-size: 0.8em; font-weight: bold; …; margin-left: 0.5rem">ORG</span>
  </mark> … </div>
```

Dependency markup is a single inline SVG:

```html
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xml:lang="en" id="{uuid}-0"
     class="displacy" width="…" height="…" direction="ltr"
     style="max-width: none; height: …px; color: #000000; background: #ffffff; font-family: Arial; direction: ltr">
  <text class="displacy-token">…<tspan class="displacy-word">…</tspan><tspan class="displacy-tag">…</tspan></text>
  <g class="displacy-arrow"><path class="displacy-arc" id="arrow-{id}-{i}" …/><text><textPath xlink:href="#arrow-{id}-{i}">nsubj</textPath></text>…</g>
</svg>
```

- render.py escapes the token and entity text: `escape_html(text[start:end])`, `escape_html(fragment)`, `html_text = escape_html(text)`.
  I did not check whether **labels** and `title` are escaped. Keep both to trusted values that the team controls.
- SVG ids come from `uuid.uuid4().hex` plus `-{i}`, so several SVGs on one page should not have clashing arc ids.
- The SVG has `style="max-width: none"` and a fixed pixel width (wide for long sentences). **It will overflow on a phone** unless it is wrapped.

## Embedding safely in a static page

- MDN: "`innerHTML` … is probably the most common vector for cross-site scripting (XSS) attacks". It "does prevent `<script>`
  elements from executing when they are injected", but event-handler attributes (e.g. `<img onerror>`) do run.
  Mitigations: Trusted Types or sanitizing. "`Node.textContent` should be used when you know that … content should be plain text."
- Our displaCy files are generated at build time from our own pipeline, so they are trusted build output.
  The input text is MAUDE narratives and synthetic comments, but the entity text is escaped by render.py (above).
- Options:
  1. Inline the fragment at build time into the page HTML. This needs no runtime injection.
  2. `fetch('data/displacy/x.html')` and then `innerHTML` into a container, only for same-origin files the pipeline generated.
  3. `<iframe src="data/displacy/x.html" title="…">` gives isolation, but sizing is awkward and it needs `page=True` for a full document.

```css
.displacy-wrap { overflow-x: auto; -webkit-overflow-scrolling: touch; max-width: 100%; }
.displacy-wrap svg.displacy { display: block; }   /* keep native width; scroll horizontally */
```

## Gotchas

- Without `jupyter=False`, running under IPython returns a display object instead of a string, and you write nothing useful.
- Labels on custom entity types are drawn in the entity background color. Check the text against the background for 4.5:1 (note 04),
  because the default pastel colors are designed for black text.
- Dependency SVGs of long MAUDE sentences become very wide. Render sentence by sentence (`list(doc.sents)`), use `compact=True`,
  or pick short showcase sentences.
- Fonts: the SVG sets `font-family: Arial` inline. Override it with the `font` option rather than with CSS.
- Never inject user input from the live analyzer as HTML. The Pyodide path has no spaCy, so the live box must build DOM nodes with `textContent`.

## Applying this in OR Insight

- spaCy stage: `displacy.render(doc, style="ent", page=False, jupyter=False, options={"ents":[...], "colors":{...}})`
  written to `data/displacy/*.html`. Use a palette that is colorblind-checked and has dark-text contrast.
- Viz specialist: wrap each fragment in `.displacy-wrap` (horizontal scroll) inside a `<figure>` whose `<figcaption>`
  states the source (MAUDE or synthetic) and gives a short text summary of the entities.
- Load the fragments only from same-origin build output. Do not use `innerHTML` for anything a user typed.
- Agree on the label set and colors with the spaCy expert, so the legend in the dashboard matches the displaCy colors.
