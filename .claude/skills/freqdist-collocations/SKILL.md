---
name: freqdist-collocations
description: "Counting terms and finding recurring problem phrases with NLTK FreqDist, ConditionalFreqDist and Bigram/Trigram collocation finders. Use when producing terms.json / collocations.json or designing those charts."
metadata:
  primary-owners: ["nltk-expert"]
  working-knowledge: ["viz-specialist"]
---

# FreqDist & collocations

**Primary owner(s):** nltk-expert · **Also used by:** viz-specialist

## Rules
- Inputs: tokens after `nltk-text-processing` stopword filtering, alphabetic only (keep `_` joined MWEs).
- `FreqDist`: top 25 overall and top 25 in **negative** comments; `ConditionalFreqDist` keyed by `category`, `role`, `manufacturer`, `source`.
- Collocations on negative comments: `BigramCollocationFinder.from_words`, `apply_freq_filter(3)`, `apply_word_filter(stop or non-alpha)`; rank with `likelihood_ratio` (default) and also report `pmi`. Trigrams likewise.
- Always report raw counts next to scores; never show PMI without the frequency filter.
- Output shape (terms.json / collocations.json): `[{"ngram": ["staple","misfire"], "count": 12, "score": 41.3, "measure": "likelihood_ratio", "source": "all|maude|synthetic"}]`.
- New frequent collocations naming items are proposed to the spaCy expert as gazetteer patterns.

## References
`docs/01-nltk.md` §4–5, `knowledge/nltk-expert/04-freqdist.md`, `05-collocations.md`.
