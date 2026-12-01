---
name: vader-sentiment
description: "Scoring OR staff feedback with NLTK VADER plus OR Insight's domain lexicon (data/lexicon/or_lexicon.json). Use when computing, tuning, or evaluating sentiment scores."
metadata:
  primary-owners: ["nltk-expert"]
  working-knowledge: ["spacy-expert", "qa-engineer"]
---

# VADER sentiment with the OR lexicon

**Primary owner(s):** nltk-expert · **Also used by:** spacy-expert, qa-engineer

## Rules
- `SentimentIntensityAnalyzer()` then `sia.lexicon.update(json.load(or_lexicon.json))`. The JSON file is the **only** place lexicon changes live; build and Pyodide load the same file.
- Labels from `compound`: ≥ 0.05 positive, ≤ -0.05 negative, else neutral.
- Score raw-cased sentences (VADER uses CAPS emphasis and "!"); split with `sent_tokenize`; keep per-sentence scores.
- Neutralize OR-neutral words present in stock VADER: `cut` (-1.1), `block` (-1.9), `trauma` (-1.8), `tumor` (-1.6) → 0.0.
- Add missing domain words, e.g. `misfire/misfired` -2.5, `jammed` -2.0, `backordered` -1.5, `bioburden` -2.5, `sharp` +1.5, `ergonomic` +2.0, `reliable` +2.0.
- Aspect scoring: score the opinion phrase (opinion token + `neg`/`advmod` children) found by the spaCy expert (skill `aspect-sentiment-parsing`).
- Every lexicon change needs a before/after number on the gold set (skill `evaluation-metrics`).

## References
`docs/01-nltk.md` §3, `knowledge/nltk-expert/03-vader.md`.
