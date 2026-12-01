---
name: aspect-sentiment-parsing
description: "Linking opinions to the instrument/supply/equipment they describe using spaCy dependency parses, then scoring them with VADER. Use when writing or debugging aspect\u2194opinion extraction or entity-level sentiment."
metadata:
  primary-owners: ["spacy-expert"]
  working-knowledge: ["nltk-expert", "qa-engineer"]
---

# Dependency-based aspect sentiment

**Primary owner(s):** spacy-expert · **Also used by:** nltk-expert, qa-engineer

## Rules
- Extract `(aspect, opinion, negated)` from: `amod` (dull → scissors), `acomp` + `nsubj` (clamp was loose), verb + `nsubj`/`dobj` (stapler misfired / love drapes), `conj` of `amod` (cheap and flimsy gowns). `neg` child ⇒ negated.
- Post-filters: opinion POS ∈ {ADJ, VERB}; opinion not inside an entity span; skip light verbs (get, keep, have, make, use, do) and follow `xcomp`; drop pronoun aspects.
- Expand aspect token to its entity span (preferred) or noun chunk; map to canonical `ent_id_`.
- Score = VADER `compound` of the opinion phrase (opinion + `neg`/`advmod` children), lexicon from skill `vader-sentiment`.
- Fallback when no pair: assign the sentence compound to every entity in the sentence; mark `"method": "sentence_fallback"`.
- Output per comment: `aspects: [{"entity_id","label","aspect_text","opinion","negated","score","method"}]`.
- Verified cases (spaCy 3.8 + sm 3.8.0) in `docs/02-spacy.md` §5 must stay green as regression tests.

## References
`docs/02-spacy.md` §5, `knowledge/spacy-expert/04-noun-chunks-lemmas-deps.md`.
