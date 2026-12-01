# 05 — EntityRuler (rule-based entities)

Sources:
- https://spacy.io/api/entityruler
- https://spacy.io/usage/rule-based-matching (EntityRuler sections: patterns, before/after ner, IDs, pattern files, performance)

Retrieved: 2026-12-01. Local check: spaCy 3.8.18 + en_core_web_sm 3.8.0. In 3.8 the class is `spacy.pipeline.entityruler.EntityRuler` (verified with `type(ruler)`).

## What it is
API: "The entity ruler lets you add spans to the `Doc.ents` using token-based rules or exact phrase matches. It can be combined with the statistical `EntityRecognizer` to boost accuracy, or used on its own". It writes `Doc.ents`, `Token.ent_iob(_)` and `Token.ent_type(_)`. "Note that by definition each token can only have one label."

## Config (`nlp.add_pipe("entity_ruler", config={...})`)
| Setting | Default | Meaning (quoted or condensed) |
|---|---|---|
| `phrase_matcher_attr` | `None` (= ORTH) | Attribute for the internal PhraseMatcher, "e.g. `LOWER` to match on the lowercase token text". |
| `matcher_fuzzy_compare` (v3.5) | `levenshtein_compare` | Used by `FUZZY` in token patterns. |
| `validate` | `False` | Validate patterns (passed to Matcher and PhraseMatcher). |
| `overwrite_ents` | `False` | "If existing entities are present, e.g. entities added by the model, overwrite them by matches if necessary." |
| `ent_id_sep` | `"\|\|"` | Separator used internally to join label and id. |
| `scorer` | `get_ner_prf` | Used in evaluation only. |

Verified `nlp.get_pipe_config("entity_ruler")` after our add:
`{'overwrite_ents': True, 'phrase_matcher_attr': 'LOWER', 'matcher_fuzzy_compare': {'@misc': 'spacy.levenshtein_compare.v1'}, 'validate': False, 'ent_id_sep': '||', ...}`

## Pattern format
- **Phrase pattern** (string, exact token sequence): `{"label": "ORG", "pattern": "Apple"}`
- **Token pattern** (list of dicts, one per token; same syntax as Matcher, see 06): `{"label": "GPE", "pattern": [{"LOWER": "san"}, {"LOWER": "francisco"}]}`
- **id** (optional): "Using the id attribute allows multiple patterns to be associated with the same entity." The matched span gets `ent.ent_id_` = id.

```python
patterns = [{"label": "GPE", "pattern": [{"LOWER": "san"}, {"LOWER": "francisco"}], "id": "san-francisco"},
            {"label": "GPE", "pattern": [{"LOWER": "san"}, {"LOWER": "fran"}], "id": "san-francisco"}]
ruler.add_patterns(patterns)
```

## Placement relative to `ner` (quoted from the usage guide)
"If it's added before the `"ner"` component, the entity recognizer will respect the existing entity spans and adjust its predictions around it. ... If it's added after the `"ner"` component, the entity ruler will only add spans to the `doc.ents` if they don't overlap with existing entities predicted by the model. To overwrite overlapping entities, you can set `overwrite_ents=True`".

Verified on "The tray was missing a Kelly clamp." with pattern `[{"LOWER":"kelly"},{"LEMMA":"clamp"}]`:
| add_pipe args | doc.ents |
|---|---|
| (default: last, after ner) | `('Kelly', 'PERSON')`: the rule is **blocked** |
| `config={"overwrite_ents": True}` (after ner) | `('Kelly clamp', 'INSTRUMENT')` |
| `before="ner"` | `('Kelly clamp', 'INSTRUMENT')` |
| `before="ner", config={"overwrite_ents": True}` | `('Kelly clamp', 'INSTRUMENT')` |

Overlap resolution within the ruler: "When matches overlap in a Doc, the entity ruler prioritizes longer patterns over shorter, and if equal the match occurring first in the Doc is chosen."

## Methods and properties
- `add_patterns(patterns)`: list of dicts. Phrase patterns are run through `nlp.pipe` (with components *after* the ruler disabled), so attributes like LOWER or POS are available.
- `remove(id)` (v3.2.1): removes all patterns with that id. Raises `ValueError` if the id is unknown.
- `labels`, `ent_ids`, `patterns` (the original dicts), `len(ruler)` (number of patterns), `"LABEL" in ruler`.
- Verified: `ruler.labels → ('EQUIPMENT','INSTRUMENT','MANUFACTURER')`, `ruler.ent_ids → ('northbeam','c_arm','metzenbaum_scissors')`, `len(ruler) → 3`.
- `initialize(get_examples, *, nlp=None, patterns=None)`: used from a training config. It clears the existing patterns first.
- `clear()` resets all patterns. Calling the ruler with zero patterns gives warning W036.

## Saving and loading patterns
- `ruler.to_disk("x.jsonl")`: if the path ends in `.jsonl`, **only the patterns** are written as JSONL. If it is a directory, it gets `patterns.jsonl` plus a `cfg` holding `overwrite`, `phrase_matcher_attr` and `ent_id_sep`.
- `ruler.from_disk(path)` accepts a JSONL file or that directory, **clears existing patterns**, and returns the ruler, so it can be chained: `nlp.add_pipe("entity_ruler").from_disk("./patterns.jsonl")`.
- `nlp.to_disk()` automatically saves the ruler's `patterns.jsonl` and config (verified: `pipe_out/entity_ruler/{cfg, patterns.jsonl}`).
- Verified JSONL line written: `{"label":"MANUFACTURER","pattern":"Medline"}`.

## Performance note (usage guide)
For many phrase patterns (roughly >10,000), each pattern is processed by `nlp`. Workaround from the docs:
```python
with nlp.select_pipes(enable="tagger"):   # or enable=[] when matching on ORTH/LOWER
    ruler.add_patterns(patterns)
```

## Gotchas
- **Phrase-pattern tokenization must match the text's tokenization.** Verified: phrase `"c-arm"` with `phrase_matcher_attr="LOWER"` matched "C-arm" because both tokenize as `c`, `-`, `arm`. Write token patterns as `[{"LOWER":"c"},{"ORTH":"-"},{"LOWER":"arm"}]`, not `{"LOWER":"c-arm"}` (that token never exists).
- Phrase patterns are case-sensitive unless `phrase_matcher_attr="LOWER"` is set. The setting does **not** handle plurals: a "lap sponge" pattern doesn't match "lap sponges". Add plurals or use token patterns with `LEMMA` / `IN`.
- `LEMMA` in token patterns depends on the tagger (see 04: `scissors` → `scissor`). Use `LOWER` + `IN` for irregular nouns.
- `from_disk` replaces patterns, it does not append. Call `add_patterns` after it if you need extra rules.
- `ent_id_sep` "||" must not appear in your ids or labels.
- With `before="ner"` the statistical model can still add **non-overlapping** entities (e.g. `Tuesday` as DATE was kept in our test).

## Applying this in OR Insight
- `ruler = nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True, "phrase_matcher_attr": "LOWER", "validate": True})`, then `ruler.from_disk("data/patterns/or_patterns.jsonl")`.
- Every pattern line carries an `id`, which becomes the dashboard's canonical item key (`ent.ent_id_`).
- Run `validate: True` in the build/test step so an unsupported key fails loudly. Verified: `{"CASEINSENSITIVE": "world"}` raises `MatchPatternError ... Extra inputs are not permitted`. Lower-case attribute keys such as `{"lower": "ok"}` are accepted and work.
- Unit-test the eponymous instruments (Kelly, Allis, Babcock, Metzenbaum, DeBakey) so they never come out as PERSON.
- Export the same JSONL to `{phrase: [label, id]}` for the in-browser NLTK fallback. Only phrase-type patterns translate cleanly; token patterns with `OP`/`IN` need expanding into their variants.
