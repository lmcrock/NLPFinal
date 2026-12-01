# 01 — spaCy pipelines and the `Language` object

Sources:
- https://spacy.io/usage/processing-pipelines
- https://spacy.io/api/language
- https://spacy.io/api/top-level (spacy.load table)

Retrieved: 2026-12-01 (spacy.io read through the Firecrawl scraper; direct fetch of spacy.io was blocked in this sandbox).
Local check: spaCy 3.8.18 + en_core_web_sm 3.8.0, Python 3.13.

## What `spacy.load` does

Docs: the package's `config.cfg` says which language class and components to use. spaCy then
1. gets the language class (`get_lang_class("en")`) and initializes it;
2. iterates over the pipeline names and calls `nlp.add_pipe(name, config={...})` for each;
3. calls `nlp.from_disk(data_path)` to load the binary weights.

Quote: "When you call `nlp` on a text, spaCy will tokenize it and then call each component on the `Doc`, in order."

```python
doc = nlp.make_doc("This is a sentence")  # tokenizer only
for name, proc in nlp.pipeline:           # then each component in order
    doc = proc(doc)
```

### `spacy.load(name, *, vocab=True, disable=[], enable=[], exclude=[], config={})`
| Param | Meaning (from the API table) |
|---|---|
| `name` | Package name or path. |
| `disable` | "Disabled pipes will be loaded but they won't be run unless you explicitly enable them by calling `nlp.enable_pipe`." |
| `enable` (v3.4) | "All other pipes will be disabled." Raises an error if it conflicts with `disable`. |
| `exclude` (v3.0) | "Excluded components won't be loaded." |
| `config` | Overrides, as a nested dict or dot notation, e.g. `"components.name.value"`. |

**Disable vs exclude:** a disabled component is still loaded and is saved with `to_disk` (still disabled). An excluded component is never loaded, so there is no reference to it.

## Inspecting the pipeline (verified locally)

```python
import spacy
nlp = spacy.load("en_core_web_sm")
nlp.pipe_names       # ['tok2vec', 'tagger', 'parser', 'attribute_ruler', 'lemmatizer', 'ner']
nlp.component_names  # [..., 'senter', ...]  includes disabled components
nlp.disabled         # ['senter']
nlp.batch_size       # 256  (value stored in this package's config)
```
`nlp.pipeline` gives `(name, component)` tuples. `nlp.components` and `nlp.component_names` include disabled components. `nlp.pipe_labels` lists labels by component. `nlp.analyze_pipes(pretty=True)` prints which attributes each component assigns and requires.

## `nlp.add_pipe(factory_name, name=None, *, before=None, after=None, first=None, last=None, source=None, config=None, validate=True)`
- "Only one of `before`, `after`, `first` or `last` can be set. Default behavior is `last=True`."
- `before`/`after` take a component name or an index.
- `config` is merged with the factory's `default_config`.
- `source=other_nlp` copies a trained component from another pipeline.
- Returns the component, e.g. `ruler = nlp.add_pipe("entity_ruler", before="ner")`.
- Related methods: `has_pipe`, `get_pipe`, `replace_pipe`, `rename_pipe`, `remove_pipe` (returns `(name, component)`), `disable_pipe`, `enable_pipe`.

## Temporarily switching components off: `select_pipes`

```python
with nlp.select_pipes(disable=["tagger", "parser", "lemmatizer"]):
    doc = nlp("I won't be tagged and parsed")

disabled = nlp.select_pipes(disable="ner")   # without a with-block
doc = nlp("I won't have named entities")
disabled.restore()

with nlp.select_pipes(enable="parser"):       # everything else is off
    doc = nlp("I will only be parsed")
```
`nlp.pipe(texts, disable=[...])` and `nlp(text, disable=[...])` also take a `disable` list for one call.

## Batch processing: `nlp.pipe(texts, *, as_tuples=False, batch_size=None, disable=[], component_cfg=None, n_process=1)`
- Yields `Doc`s "in the order of the original text". Docs: "usually more efficient than processing texts one-by-one."
- `as_tuples=True`: input `(text, context)` and output `(doc, context)`. Use this to carry a comment ID along.
- `n_process`: "Number of processors to use. Defaults to 1." `-1` means all CPUs ("use with caution!").
- Docs warning: the `spawn` start method (macOS since Python 3.8, and Windows) "can be slow for larger models because the model data is copied in memory for each new process". "For shorter tasks ... it can be faster to use a smaller number of processes with a larger batch size."
- The default `batch_size` is `nlp.batch_size`. The Language API says it defaults to 1000, but `en_core_web_sm` 3.8.0 sets 256 (verified).

```python
records = [("The clamp was loose.", {"id": "c1"}), ("Stapler misfired.", {"id": "c2"})]
for doc, ctx in nlp.pipe(records, as_tuples=True, batch_size=256):
    print(ctx["id"], [(e.text, e.label_) for e in doc.ents])
```

## Saving and loading the whole pipeline
- `nlp.to_disk(path, *, exclude=[])`: "delegates to the `to_disk` methods of the individual pipeline components", so weights and EntityRuler patterns are both saved.
- `nlp.from_disk(path)` modifies the object in place. In practice, use `spacy.load(path)` to rebuild from the saved `config.cfg`.
- Verified: after `add_pipe("entity_ruler")`, `nlp.to_disk("pipe_out")` writes `config.cfg`, `meta.json`, `tokenizer`, `vocab`, one folder per component (including the disabled `senter`), and `entity_ruler/{cfg, patterns.jsonl}`. `spacy.load("pipe_out")` restores the ruler.
- `to_bytes`/`from_bytes` alone do not rebuild the pipeline. The docs say "you also need to handle the config".
- `nlp.memory_zone()` (v3.8) is a context manager that frees resources allocated inside the block. It is useful for long-running services and not needed for a one-off build.

## Gotchas
- The v3.0 example on the pipelines page shows `[..., 'ner', 'attribute_ruler', 'lemmatizer']`. The installed 3.8.0 package actually runs `attribute_ruler, lemmatizer` **before** `ner` (verified). Always print `nlp.pipe_names` rather than relying on doc examples.
- `senter` exists but is disabled. Sentence boundaries come from the `parser`. If you disable the parser you lose `doc.sents` and `doc.noun_chunks`, unless you run `nlp.enable_pipe("senter")` (which gives sentences, but no noun chunks).
- Disabling `tagger` or `attribute_ruler` degrades lemmas, because the rule lemmatizer needs POS.
- `Language.max_length` defaults to `10**6` characters per text.
- Don't call `nlp(text)` in a Python loop over thousands of comments. Use `nlp.pipe`.

## Applying this in OR Insight
- Build script: `nlp = spacy.load("en_core_web_sm")`, then `nlp.add_pipe("entity_ruler", before="ner", config={...})`, then assert `nlp.pipe_names` in a test so a model upgrade can't silently reorder components.
- Process the corpus with `nlp.pipe(((text, meta) for ...), as_tuples=True, batch_size=256)`. Keep `n_process=1` on Netlify: the corpus is a few thousand short comments, and spawning workers costs more than it saves.
- For count-only passes (lemma or issue frequency) that don't need entities, wrap the pass in `with nlp.select_pipes(disable=["ner", "entity_ruler"])`.
- Optionally `nlp.to_disk("models/or_insight_nlp")` to snapshot the exact pipeline (rules included). Rebuilding from `en_core_web_sm` plus `or_patterns.jsonl` at build time is equally reproducible if the versions are pinned.
