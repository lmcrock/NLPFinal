---
name: nltk-text-processing
description: "How OR Insight tokenizes and filters text with NLTK: word/sent tokenizers, punkt_tab, MWETokenizer with the shared gazetteer, edit_distance, and the custom stopword policy. Use when touching tokenization or stopword code (build or Pyodide)."
metadata:
  primary-owners: ["nltk-expert"]
  working-knowledge: ["spacy-expert", "data-engineer", "qa-engineer"]
---

# NLTK tokenization & stopwords

**Primary owner(s):** nltk-expert · **Also used by:** spacy-expert, data-engineer, qa-engineer

## Rules
- NLTK **3.9.4** everywhere (matches Pyodide). Data packages: `punkt_tab`, `stopwords`, `vader_lexicon` (not `punkt`).
- Pipeline: `normalize()` (skill `text-normalization`) → `word_tokenize` → lowercase → abbreviation map → `MWETokenizer` built from `or_gazetteer.json` (separator `_`).
- Sentences: `sent_tokenize` for per-sentence VADER.
- Stopwords = `stopwords.words("english")` **minus** negations/intensifiers (`not, no, nor, never, n't` and the full n't forms, `very, too, again, off, out, down`); note `word_tokenize` makes "didn't" → `did` + `n't` **plus** domain stopwords (`case, patient, procedure, surgery, room, today, used, use, ...`) tuned from FreqDist.
- Never remove stopwords before VADER.
- Fuzzy match misspelled items with `nltk.edit_distance` (≤ 2 for tokens ≥ 6 chars) against gazetteer keys.
- The same functions must run unchanged in Pyodide (`site/py/live_analyzer.py`): no file-system assumptions beyond `nltk.data.path`.

## References
`docs/01-nltk.md` §1–2, `knowledge/nltk-expert/01-tokenizers.md`, `02-stopwords.md`, `06-data-downloads.md`.
