# 07 — displaCy: rendering entities and parses to static HTML

Sources:
- https://spacy.io/usage/visualizers
- https://spacy.io/api/top-level (displacy.render / displacy.serve tables and the options tables)

Retrieved: 2026-12-01. Local check: spaCy 3.8.18 + en_core_web_sm 3.8.0.

## `render` vs `serve`
- `displacy.serve(docs, style="dep", page=True, minify=False, options=None, manual=False, port=5000, host="0.0.0.0", auto_select_port=False)` starts a local web server. It is for development only.
- `displacy.render(docs, style="dep", page=False, minify=False, options=None, manual=False, jupyter=None)` returns "The rendered HTML markup" as `str`. Docs: "If you don't need the web server and just want to generate the markup – for example, to export it to a file or serve it in a custom way – you can use `displacy.render`."
- `docs` can be a `Doc`, a `Span`, or a list of them (or dicts when `manual=True`). Pass `list(doc.sents)` to get one visualization per sentence.
- `style`: `"dep"` (default), `"ent"`, or `"span"` (v3.3).
- `page=True` wraps the output in a full HTML page. `page=False` (the render default) returns a fragment. `minify=True` gives compact markup.
- `jupyter=None` means auto-detect. In a notebook, `render` displays the markup instead of returning a plain string, so pass **`jupyter=False`** in scripts to be safe.

## Options
**ent** (`style="ent"`):
| Option | Meaning |
|---|---|
| `ents` | "Entity types to highlight or None for all types (default)." |
| `colors` | "Color overrides. Entity types should be mapped to color names or values." Any CSS `background` value works, including gradients. |
| `template` | Custom HTML format string using `{bg}`, `{text}`, `{label}`. |
| `kb_url_template` (v3.2.1) | URL template for KB ids. |

Docs: "Internally, the visualizer knows nothing about available entity types and will render whichever spans and labels it receives. This makes it especially easy to work with custom entity types." Built-in colours exist only for the trained pipelines' labels, so **give custom labels colours yourself**.

**dep** (`style="dep"`): `compact` (False), `fine_grained` (False: use `tag_` instead of `pos_`), `add_lemma` (False), `collapse_punct` (True), `collapse_phrases` (False: merge noun phrases), `color` ("#000000"), `bg` ("#ffffff"), `font` ("Arial"), `offset_x` (50), `arrow_stroke` (2), `arrow_width` (10, or 8 compact), `arrow_spacing` (20 / 12), `word_spacing` (45), `distance` (175 / 150).

**span** (`style="span"`): `spans_key` (default `"sc"`, reads `doc.spans[key]`), `templates`, `kb_url_template`, `colors`. Use this style for **overlapping** spans, which `ent` cannot show.

Title per doc: `doc.user_data["title"] = "..."`.

## Minimal build-time example (verified to return `str`)
```python
from pathlib import Path
from spacy import displacy

COLORS = {"INSTRUMENT": "#fbbf77", "SUPPLY": "#9ad0f5", "EQUIPMENT": "#b5e48c",
          "MANUFACTURER": "#d0bfff", "ISSUE": "#ff9b9b"}
opts = {"ents": list(COLORS) + ["ORG", "PRODUCT"], "colors": COLORS}

html = displacy.render(doc, style="ent", page=False, jupyter=False, options=opts)
svg = displacy.render(doc, style="dep", jupyter=False, options={"compact": True, "add_lemma": True})
Path("site/examples/c1-ents.html").write_text(html, encoding="utf-8")
Path("site/examples/c1-dep.svg").write_text(svg, encoding="utf-8")
```
Verified: `ent` output starts with `<div class="entities" style="line-height: 2.5; direction: ltr">`. `dep` output starts with `<svg xmlns="http://www.w3.org/2000/svg" ... id="<random hex>"`.

## Manual mode (no spaCy needed at render time)
With `manual=True` you pass dicts. Helpers convert Docs: `displacy.parse_deps`, `displacy.parse_ents`, `displacy.parse_spans`. ENT format from the docs:
```python
{"text": "But Google is starting from behind.",
 "ents": [{"start": 4, "end": 10, "label": "ORG"}], "title": None}
```

Web apps, quoted: "it's not recommended to only wrap and serve the displaCy renderer. Instead, you should only rely on the server to perform spaCy's processing capabilities, and use a client-side implementation like `displaCy.js` to render the JSON-formatted output."

## Gotchas
- A Doc with no entities still renders, but spaCy warns `W006 No entities to visualize found in Doc object` (verified). Skip such docs or silence the warning in the build log.
- When the `ents` filter excludes a label, those spans are rendered as plain text. This is not an error.
- Each `dep` SVG gets a random `id` attribute, so the build output is **not byte-identical** between runs. Expect diffs if generated HTML is committed.
- `serve` blocks the process. Never call it in the Netlify build.
- The returned HTML contains inline styles but no external CSS, so it can be dropped into a static page. Verified for `style="ent"`: text is HTML-escaped (`<script>` becomes `&lt;script&gt;`, `&` becomes `&amp;`). Escaping in the `dep` SVG was not tested.
- A custom label without an entry in `colors` gets the grey default `background: #ddd` (verified).
- Long sentences make very wide `dep` SVGs. Render per sentence, use `compact=True`, and lower `distance`.

## Applying this in OR Insight
- At Netlify build time, pre-render a curated set of 10-30 example comments: `ent` HTML fragments with our label colours, plus `dep` SVGs for two or three showcase sentences (amod, acomp, neg). Write them under the site's static folder.
- Keep the colour map in one shared JSON so the in-browser highlighter (which uses the exported char offsets, see 03) matches displaCy's colours.
- Use `options={"ents": [...]}` to hide noisy stock labels (PERSON, GPE, ...) from the public page.
- Optionally export `displacy.parse_ents(doc)` JSON so the frontend can re-render or filter without spaCy (spaCy is not available in Pyodide).
