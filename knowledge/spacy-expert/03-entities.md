# 03 — Named entities: reading and setting them

Sources:
- https://spacy.io/usage/linguistic-features (Named Entity Recognition: accessing and setting entities)
- https://spacy.io/api/doc (`Doc.ents`, `Doc.set_ents`, `Doc.char_span`)
- https://spacy.io/api/span (Span attributes)
- https://spacy.io/api/token (ent_* attributes)
- https://spacy.io/api/top-level (`spacy.explain`, `util.filter_spans`)

Retrieved: 2026-12-01. Local check: spaCy 3.8.18 + en_core_web_sm 3.8.0.

## Reading entities
`doc.ents` gives "a tuple of named entity `Span` objects, if the entity recognizer has been applied."

```python
doc = nlp("Apple is looking at buying U.K. startup for $1 billion")
for ent in doc.ents:
    print(ent.text, ent.start_char, ent.end_char, ent.label_)
# Apple 0 5 ORG / U.K. 27 31 GPE / $1 billion 44 54 MONEY   (docs example)
```

### Useful `Span` attributes (api/span)
| Attr | Meaning |
|---|---|
| `start`, `end` | token offsets (`end` is the first token *after* the span) |
| `start_char`, `end_char` | character offsets into `doc.text` |
| `label` / `label_` | hash / string label |
| `ent_id` / `ent_id_` | "The string ID of the named entity the root token is an instance of." |
| `id` / `id_` | "The span's ID." |
| `kb_id_` | knowledge-base ID (not used by us) |
| `root`, `sent`, `lemma_` | syntactic head token, containing sentence, lemma string |

Verified: with an EntityRuler pattern that has `"id": "c_arm"`, both `ent.ent_id_` and `ent.id_` return `"c_arm"`. Entities from the statistical `ner` return `""`.

### Token-level IOB (api/token)
- `ent_iob_`: "`B` means the token begins an entity, `I` means it is inside an entity, `O` means it is outside an entity, and `""` means no entity tag is set." Integer `ent_iob`: 3=B, 1=I, 2=O, 0=unset.
- `ent_type_` is the label string (`""` outside entities). `Token.ent_id_` also exists.

Verified on "Synthetic Mfr A sent new Metzenbaum scissors and the C-arm broke on Tuesday." (with our ruler):
```
Synthetic Mfr A B MANUFACTURER | Surgical I MANUFACTURER | sent O | ... | C B EQUIPMENT | - I EQUIPMENT | arm I EQUIPMENT | ... | Tuesday B DATE
```

### `spacy.explain`
`spacy.explain("GPE")` returns a description string, or `None` if the term is not in the glossary. Custom labels such as `INSTRUMENT` return `None` and print warning W118.

## Setting entities
Docs: "you can't write directly to the `token.ent_iob` or `token.ent_type` attributes, so the easiest way to set entities is to use the `doc.set_ents` function and create the new entity as a `Span`."

```python
from spacy.tokens import Span
doc = nlp("fb is hiring a new vice president of global policy")
fb_ent = Span(doc, 0, 1, label="ORG")            # TOKEN indices, not characters
doc.set_ents([fb_ent], default="unmodified")      # option 1: keep the other ents
doc.ents = list(doc.ents) + [fb_ent]              # option 2: assign a full list
fb_ent = doc.char_span(0, 2, label="ORG")         # from CHARACTER offsets
```

`Doc.set_ents(entities, *, blocked=None, missing=None, outside=None, default="outside")`:
- `default` controls tokens outside the given spans: `"blocked"`, `"missing"`, `"outside"` (the default) or `"unmodified"` (preserve the current state).
- **Gotcha:** the default `"outside"` wipes every other existing entity.

`Span(doc, start, end, label=..., kb_id=..., span_id=...)`: `span_id` sets `id_`/`ent_id_`. Verified: `Span(d,2,3,label="SUPPLY",span_id="glove")` gives `ent_id_ == "glove"`.

`Doc.char_span(start, end, label=None, kb_id=None, vector=None, alignment_mode="strict", span_id=None)`:
- Returns **None** if the offsets don't fall on token boundaries in `"strict"` mode.
- `"contract"` keeps only the tokens fully inside the range. `"expand"` includes partially covered tokens.

### Overlaps are not allowed
API (EntityRuler page): "When setting `Doc.ents` ... all the spans must be valid and non-overlapping, or an error will be thrown." Verified: overlapping spans raise `ValueError [E1010] Unable to set entity information for token 0 which is included in more than one span ...`.

Fix with `spacy.util.filter_spans(spans)`: "Filter a sequence of Span objects and remove duplicates or overlaps. ... When spans overlap, the (first) longest span is preferred over shorter spans."

```python
from spacy.util import filter_spans
doc.ents = filter_spans(list(doc.ents) + my_new_spans)
```

## Gotchas
- `Span(doc, start, end)` uses token indices, and `doc.char_span` uses character offsets. Mixing them up silently produces the wrong span (or `None`).
- `doc.ents = ...` / `set_ents` replace the annotation. When adding entities inside a Matcher callback, append (`doc.ents += (span,)`), as the docs example does, and still avoid overlaps.
- Statistical labels on OR text are noisy: verified "a Kelly clamp" → `Kelly` = PERSON with the stock model.
- `ent.label_` is the label. `ent.ent_id_` is our canonical id (set only by EntityRuler patterns with `id`, or `span_id`).
- `start_char`/`end_char` index the text that spaCy processed. If we run spaCy on a sentence-cased copy of an ALL-CAPS MAUDE text, the offsets still line up with `text_raw` only as long as the transform keeps the length the same (`.lower()`/`.capitalize()` do for ASCII).

## Applying this in OR Insight
- Per comment, export `[{"text": e.text, "label": e.label_, "id": e.ent_id_ or None, "start": e.start_char, "end": e.end_char} for e in doc.ents]` to JSON. The browser can highlight spans from the char offsets without spaCy.
- Aggregate the dashboard by `ent_id_` (canonical item) and fall back to `ent.lemma_.lower()` when the id is empty (`ORG`/`PRODUCT` from `ner`).
- Keep a whitelist of labels to export: `INSTRUMENT, SUPPLY, EQUIPMENT, MANUFACTURER, ISSUE, ORG, PRODUCT, CARDINAL, DATE, TIME, QUANTITY`. Drop `PERSON` (staff names would be privacy-sensitive, and eponymous instruments are mislabeled anyway).
- Use `filter_spans` whenever Matcher `ISSUE` spans are merged into `doc.ents`.
