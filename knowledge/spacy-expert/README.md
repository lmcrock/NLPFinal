# spaCy expert: reference notes (index)

Reference notes for the OR Insight **spaCy expert** agent. spaCy runs **only at Netlify build time** (it is not available in Pyodide). Its outputs (entities, aspects, lemmas, pre-rendered displaCy HTML) are exported as static JSON/HTML for the browser.

Project context: [`docs/02-spacy.md`](../../docs/02-spacy.md).
Retrieved: 2026-12-01. spacy.io was read through the Firecrawl scraper (a direct fetch from this sandbox was blocked). Behaviour was cross-checked locally with **spaCy 3.8.18 + en_core_web_sm 3.8.0** (Python 3.13). Anything marked *unverified* was not confirmed by either route.

## Read order
| # | File | One-line summary |
|---|---|---|
| 1 | [01-pipelines.md](01-pipelines.md) | `spacy.load` (disable/enable/exclude), `pipe_names`, `add_pipe` placement, `select_pipes`, `nlp.pipe` batching and `as_tuples`, `to_disk`. |
| 2 | [02-en-core-web-sm.md](02-en-core-web-sm.md) | Model card: components, 18 NER labels, parser labels, accuracy (ENTS_F 0.84), size, pinned 3.8.0 wheel URL, `spacy validate`. |
| 3 | [03-entities.md](03-entities.md) | `doc.ents`, Span `label_`/`ent_id_`/`start_char`, `ent_iob_`, `spacy.explain`, `set_ents`/`char_span`, overlaps and `filter_spans`. |
| 4 | [04-noun-chunks-lemmas-deps.md](04-noun-chunks-lemmas-deps.md) | Noun chunks, tree navigation, rule lemmatizer quirks, verified parses for amod/acomp/nsubj(pass)/dobj/attr/neg/conj/xcomp/compound. |
| 5 | [05-entity-ruler.md](05-entity-ruler.md) | EntityRuler config, token vs phrase patterns, `id`, JSONL I/O, verified before/after-`ner` behaviour. |
| 6 | [06-matchers.md](06-matchers.md) | Matcher attributes, OP and predicates, callbacks, `greedy`, PhraseMatcher `attr="LOWER"`, `filter_spans`. |
| 7 | [07-displacy.md](07-displacy.md) | `render` vs `serve`, ent/dep/span options and colours, static-HTML export, manual mode. |

## Key decisions these notes support
1. `nlp = spacy.load("en_core_web_sm")`, then `add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True, "phrase_matcher_attr": "LOWER", "validate": True})`, then `ruler.from_disk("data/patterns/or_patterns.jsonl")`.
2. Every pattern has an `id`, so `ent.ent_id_` gives the canonical dashboard item.
3. Pin `spacy==3.8.*` plus the `en_core_web_sm-3.8.0` wheel URL in requirements.txt.
4. Process the corpus with `nlp.pipe(..., as_tuples=True, batch_size=256)` and `n_process=1`.
5. Pre-render showcase comments with `displacy.render(..., page=False, jupyter=False, options={"ents", "colors"})`.

## Verified surprises worth remembering
- The stock NER tags "a **Kelly** clamp" as `Kelly`/PERSON. A ruler placed *after* `ner` without `overwrite_ents` cannot fix it.
- `scissors` → lemma `scissor`. Lemmas follow the predicted POS ("jammed" tagged ADJ keeps `jammed`).
- `nlp.batch_size` is 256 for this package, while the Language API documents a default of 1000.
- Installed pipeline order is `... attribute_ruler, lemmatizer, ner`. A v3.0 example in the docs shows `ner` earlier.
- `noun_chunks`/`sents` raise E029/E030 if the parser is disabled.

## Sources (all read 2026-12-01)
- https://spacy.io/usage/processing-pipelines
- https://spacy.io/api/language
- https://spacy.io/api/top-level
- https://spacy.io/models/en
- https://spacy.io/usage/models
- https://spacy.io/usage/linguistic-features
- https://spacy.io/api/doc
- https://spacy.io/api/span
- https://spacy.io/api/token
- https://spacy.io/api/entityruler
- https://spacy.io/usage/rule-based-matching
- https://spacy.io/api/matcher
- https://spacy.io/api/phrasematcher
- https://spacy.io/usage/visualizers

Not fetched (facts covered by local verification instead): https://spacy.io/api/lemmatizer, https://spacy.io/api/annotation / glossary (label descriptions taken from `spacy.explain`).
