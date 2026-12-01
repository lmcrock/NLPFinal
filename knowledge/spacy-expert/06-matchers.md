# 06 — Matcher and PhraseMatcher

Sources:
- https://spacy.io/api/matcher
- https://spacy.io/api/phrasematcher
- https://spacy.io/usage/rule-based-matching
- https://spacy.io/api/top-level (`util.filter_spans`)

Retrieved: 2026-12-01. Local check: spaCy 3.8.18 + en_core_web_sm 3.8.0.

## Matcher (token patterns)
`Matcher(vocab, validate=False, fuzzy_compare=levenshtein_compare)`. The vocab "must be shared with the documents the matcher will operate on" (use `nlp.vocab`).

### Token attributes allowed in a pattern dict
`ORTH`/`TEXT` (verbatim), `NORM`, `LOWER`, `LENGTH`, `IS_ALPHA`, `IS_ASCII`, `IS_DIGIT`, `IS_LOWER`, `IS_UPPER`, `IS_TITLE`, `IS_PUNCT`, `IS_SPACE`, `IS_STOP`, `IS_SENT_START`, `LIKE_NUM`, `LIKE_URL`, `LIKE_EMAIL`, `SPACY` (trailing space), `POS`, `TAG`, `MORPH`, `DEP`, `LEMMA`, `SHAPE`, `ENT_TYPE`, `ENT_IOB`, `ENT_ID`, `ENT_KB_ID`, `_` (custom extensions), `OP`.
`{}` is a wildcard for any single token. Docs on why some Token attributes are missing: "the Matcher loops over the Cython data ... all of the attributes that refer to computed properties can't be accessed."

### `OP` quantifiers
| OP | Meaning |
|---|---|
| `!` | match exactly 0 times (negation) |
| `?` | 0 or 1 |
| `+` | 1 or more |
| `*` | 0 or more |
| `{n}`, `{n,m}`, `{n,}`, `{,m}` | counted repetitions |

### Value predicates (dict instead of a plain value)
`IN`, `NOT_IN`, `IS_SUBSET`, `IS_SUPERSET`, `INTERSECTS` (for MORPH/list attrs), `==`, `>=`, `<=`, `>`, `<` (numbers), `REGEX` ("matches the regular expression at any position in the string"), and `FUZZY` / `FUZZY1`..`FUZZY9` (Levenshtein; plain `FUZZY` allows "at least 2 and up to 30% of the pattern string length"). Since v3.5, REGEX/FUZZY can be combined with IN/NOT_IN: `{"TEXT": {"FUZZY": {"IN": [...]}}}`.

### API
- `matcher.add(match_id, patterns, *, on_match=None, greedy=None)`: `patterns` is a **list of patterns** (each a list of dicts). Adding to an existing id extends it, and "An `on_match` callback will be overwritten". `greedy="FIRST"|"LONGEST"` filters overlapping matches *within that rule*.
- `matcher(doclike, *, as_spans=False, allow_missing=False, with_alignments=False)` returns `[(match_id_hash, start, end), ...]`, or Spans labelled with the rule name when `as_spans=True`.
- `matcher.remove(key)` (raises KeyError if missing), `matcher.get(key)` returns `(on_match, patterns)`. `len(matcher)` is the number of **rules**, not patterns.
- Get the rule name with `nlp.vocab.strings[match_id]`.

Verified example (issue detection):
```python
from spacy.matcher import Matcher
m = Matcher(nlp.vocab, validate=True)
m.add("JAM", [[{"LEMMA": "jam"}]])
m.add("MISFIRE", [[{"LOWER": {"REGEX": "^misfir"}}]])
m.add("NEG_WORK", [[{"LEMMA": {"IN": ["do", "be"]}}, {"LOWER": "not"}, {"POS": "VERB", "OP": "?"}]], greedy="LONGEST")
doc = nlp("The stapler jammed, kept misfiring and did not work. It jams a lot.")
[(nlp.vocab.strings[i], doc[s:e].text) for i, s, e in m(doc)]
# [('JAM','jammed'), ('MISFIRE','misfiring'), ('JAM','jams'), ('NEG_WORK','did not work')]
```

### `on_match` callbacks
The signature is `callback(matcher, doc, i, matches)`, and `matches[i]` is the current `(match_id, start, end)`. Docs example (adds an entity, appending rather than overwriting):
```python
def add_event_ent(matcher, doc, i, matches):
    match_id, start, end = matches[i]
    entity = Span(doc, start, end, label="EVENT")
    doc.ents += (entity,)
matcher.add("GoogleIO", [pattern], on_match=add_event_ent)
```
Callbacks run when you call `matcher(doc)`. They receive the full match list, so they can resolve overlaps themselves.

## PhraseMatcher (large term lists)
`PhraseMatcher(vocab, attr="ORTH", validate=False)`. Docs: "Matching on the attribute `LOWER` will result in case-insensitive matching". Other attributes (e.g. `SHAPE`, `POS`) are possible but "can easily get confusing".
- `add(key, docs, *, on_match=None)`: `docs` is a list of `Doc` patterns.
- `__call__(doclike, *, as_spans=False)`, `remove(key)`, `len()`, and `in` behave as in the Matcher.
- Build patterns with the tokenizer only (fast, no pipeline): `nlp.make_doc(text)` or `list(nlp.tokenizer.pipe(texts))`. With `validate=True`, spaCy warns if the pattern Docs carry annotations that aren't needed (e.g. POS tags when matching on text), because that "can often lead to significantly worse performance".

Verified:
```python
from spacy.matcher import PhraseMatcher
pm = PhraseMatcher(nlp.vocab, attr="LOWER")
pm.add("SUPPLY", list(nlp.tokenizer.pipe(["lap sponge", "Lap sponges", "staple cartridge"])))
doc = nlp("LAP SPONGE count was off; staple cartridge missing.")
# [('SUPPLY','LAP SPONGE'), ('SUPPLY','staple cartridge')]
```

## `spacy.util.filter_spans`
"Filter a sequence of Span objects and remove duplicates or overlaps. ... When spans overlap, the (first) longest span is preferred over shorter spans." Verified: `filter_spans([d[0:2], d[1:3], d[0:1]])` → `['LAP SPONGE']`.

## Gotchas
- The Matcher returns **all** overlapping matches unless you use `greedy=` or `filter_spans`. Verified: `[{"LOWER":"metzenbaum"},{"LOWER":"scissors","OP":"?"}]` returns both `Metzenbaum` and `Metzenbaum scissors`.
- Patterns that use `LEMMA`/`POS`/`DEP` need a doc processed by the full pipeline. Verified: a `LEMMA` rule on `nlp.make_doc(...)` raises `ValueError [E155] The pipeline needs to include a lemmatizer ...`. `allow_missing=True` skips that check, but the rule then won't match.
- Lemma-based rules miss tokens the tagger labels ADJ/NOUN (e.g. "jammed" as ADJ keeps its lemma `jammed`). Combine `{"LEMMA": "jam"}` with `{"LOWER": {"IN": ["jammed", "jamming"]}}`.
- PhraseMatcher matches exact token sequences on the chosen attribute. There is no plural or lemma handling, so add the variants.
- A REGEX on a token never crosses token boundaries. "C-arm" is three tokens.
- Calling the matcher does not change `doc.ents`. Write the spans yourself (with `filter_spans`) or use the EntityRuler.

## Applying this in OR Insight
- `ISSUE` detection: one Matcher rule per issue type (JAM, MISFIRE, TEAR, LEAK, MISSING, DELAY, WET_PACK, BACKORDER...), combining `LEMMA` + `LOWER IN` variants. Use `as_spans=True` and store the rule name as the issue type.
- Negated function phrases ("did not work", "won't fire") are a Matcher rule with `LEMMA IN [do, be, will]` + `LOWER IN [not, n't]` + a verb.
- MAUDE boilerplate ("IT WAS REPORTED THAT", "THE DEVICE WAS NOT RETURNED") gets a PhraseMatcher with `attr="LOWER"`. Drop those token ranges before frequency counts.
- FDA device-name lists (hundreds of names) also go in a PhraseMatcher with `attr="LOWER"`, patterns built with `nlp.tokenizer.pipe`, and results merged into `doc.ents` with `filter_spans`. Alternatively, feed them to the EntityRuler as phrase patterns with `phrase_matcher_attr="LOWER"`.
