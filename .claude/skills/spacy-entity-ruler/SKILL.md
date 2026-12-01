---
name: spacy-entity-ruler
description: "Building OR Insight's spaCy pipeline: en_core_web_sm plus an EntityRuler (before ner) with INSTRUMENT/SUPPLY/EQUIPMENT/MANUFACTURER patterns, Matcher/PhraseMatcher for issues. Use when editing or_patterns.jsonl, spacy_stage.py or build_patterns.py."
metadata:
  primary-owners: ["spacy-expert"]
  working-knowledge: ["nltk-expert", "data-engineer", "qa-engineer"]
---

# spaCy pipeline, EntityRuler & matchers

**Primary owner(s):** spacy-expert · **Also used by:** nltk-expert, data-engineer, qa-engineer

## Rules
- `nlp = spacy.load("en_core_web_sm")`; `ruler = nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True})`; `ruler.from_disk("data/patterns/or_patterns.jsonl")`.
- Why `before="ner"`: the stock model tags "a Kelly clamp" as Kelly = PERSON; a ruler after `ner` without `overwrite_ents` can't fix it (verified).
- Issue words: match `LEMMA` **or** `LOWER` inflected forms ("jammed" tagged ADJ keeps lemma `jammed`).
- Labels: `INSTRUMENT`, `SUPPLY`, `EQUIPMENT`, `MANUFACTURER` (+ optional `ISSUE` via `Matcher`). Every pattern has an `id` = canonical item id (read via `ent.ent_id_`).
- Token patterns on `LOWER`/`LEMMA`; plural-only nouns ("scissors" lemmatizes to "scissor") use `{"LOWER": {"IN": [...]}}`.
- Large FDA-derived name lists → `PhraseMatcher(nlp.vocab, attr="LOWER")`; resolve overlaps with `spacy.util.filter_spans`.
- Synthetic manufacturers are fictional; real names come only from FDA records (skill `data-ethics-privacy`).
- `build_patterns.py` also exports `or_gazetteer.json` = `{"phrase lowercased": ["LABEL", "id"]}` for NLTK/Pyodide.
- Each new pattern gets a pytest case (positive + near-miss negative).

## References
`docs/02-spacy.md` §1–2, `knowledge/spacy-expert/01-pipelines.md`, `05-entity-ruler.md`, `06-matchers.md`.
