# Collocations and N-grams (nltk.collocations, nltk.metrics.association, nltk.util)

Sources:
- https://www.nltk.org/howto/collocations.html
- https://www.nltk.org/api/nltk.collocations.html
- https://www.nltk.org/api/nltk.metrics.association.html
- https://www.nltk.org/api/nltk.util.html (fetch timed out; `ngrams` details confirmed from the local 3.10.4 docstring)

Retrieved: 2026-12-01

## Overview
- Module docstring: "Tools to identify collocations — words that often appear consecutively — within
  corpora. They may also be used to find other associations between word occurrences."
- The howto says: "Collocations are expressions of multiple words which commonly co-occur."

## Finders
```
BigramCollocationFinder(word_fd, bigram_fd, window_size=2)        # default_ws = 2
BigramCollocationFinder.from_words(words, window_size=2)
TrigramCollocationFinder(word_fd, bigram_fd, wildcard_fd, trigram_fd)  # default_ws = 3
TrigramCollocationFinder.from_words(words, window_size=3)
<Finder>.from_documents(documents)   # local docstring: "a collection of documents, each of which is a list (or iterable) of tokens"
QuadgramCollocationFinder.from_words(words)   # also exists (howto)
```
- The API docs recommend `from_words()` over building an instance directly.
- `window_size` (bigrams): "When window_size > 2, count non-contiguous bigrams, in the style of Church and
  Hanks's (1990) association ratio." `score_ngram`: "counts are scaled by a factor of 1/(window_size - 1)."
- You can also build the finder from your own FreqDists: `BigramCollocationFinder(nltk.FreqDist(tokens), nltk.FreqDist(nltk.bigrams(tokens)))`.
- `finder.ngram_fd` is the FreqDist of candidate n-grams (howto).

## Filters and ranking (AbstractCollocationFinder; docstrings from local 3.10.4, usage from howto)
| Method | Behavior |
|---|---|
| `apply_freq_filter(min_freq)` | "Removes candidate ngrams which have frequency less than min_freq." |
| `apply_word_filter(fn)` | removes ngrams where **any** `fn(w_i)` is True |
| `apply_ngram_filter(fn)` | removes ngrams where `fn(w1, w2, ...)` is True |
| `nbest(score_fn, n)` | top n ngrams (tuples only) |
| `score_ngrams(score_fn)` | list of `(ngram, score)` "ordered from highest to lowest score" |
| `above_score(score_fn, min_score)` | ngrams whose score exceeds min_score, decreasing |

The howto explains why to filter: PMI's top Genesis bigrams are "highly collocated, the expressions are also very
infrequent. Therefore it is useful to apply filters, such as ignoring all bigrams which occur less than
three times". It also says: "it is often important to remove low frequency candidates, as we lack sufficient
evidence about their significance as collocations".

Howto examples:
```python
finder = BigramCollocationFinder.from_words(words, window_size=20)
finder.apply_freq_filter(2)
ignored_words = nltk.corpus.stopwords.words('english')
finder.apply_word_filter(lambda w: len(w) < 3 or w.lower() in ignored_words)
finder.nbest(bigram_measures.likelihood_ratio, 10)

finder.apply_ngram_filter(lambda w1, w2, w3: 'and' in (w1, w3))   # trigram: 'and' not on edges
```

## Association measures
`BigramAssocMeasures`, `TrigramAssocMeasures` and `QuadgramAssocMeasures` (all from `nltk.collocations` / `nltk.metrics`).
Pass the method itself as `score_fn`: `finder.nbest(BigramAssocMeasures.pmi, 10)`.
| Measure | Doc |
|---|---|
| `raw_freq` | "Scores ngrams by their frequency" |
| `pmi` | "pointwise mutual information, as in Manning and Schutze 5.4" |
| `likelihood_ratio` | "likelihood ratios as in Manning and Schutze 5.3.4" |
| `chi_sq` | "Pearson's chi-square as in Manning and Schutze 5.3.3" |
| `student_t` | "Student's t test with independence hypothesis for unigrams, as in Manning and Schutze 5.3.1" |
| `poisson_stirling`, `jaccard` | Poisson-Stirling measure; Jaccard index |
| `mi_like(*marginals, power=3)` | "variant of mutual information ... No logarithm of the result is calculated." |

The bigram marginals are `(n_ii, (n_ix, n_xi), n_xx)`, i.e. (bigram count, (w1 count, w2 count), total). Howto check values:
`bigram_measures.pmi(20, (42, 20), 14307668)` gives `18.38`, and `likelihood_ratio(110, (2552, 221), 31777)` gives `270.72`.
`ContingencyMeasures` (nltk.metrics) wraps a measures class so it accepts raw contingency cells instead.

## nltk.util.ngrams
`ngrams(sequence, n, **kwargs)` returns an **iterator** of tuples. The kwargs are `pad_left`, `pad_right`,
`left_pad_symbol` and `right_pad_symbol`. `bigrams(seq)` and `trigrams(seq)` are shortcuts, and `everygrams(sequence, min_len=1, max_len=-1)` also exists.
```python
>>> list(ngrams([1,2,3,4,5], 3))
[(1, 2, 3), (2, 3, 4), (3, 4, 5)]
```

## Minimal OR example (run locally)
```python
from nltk.collocations import BigramCollocationFinder, BigramAssocMeasures
docs = [["staple","misfire","again"], ["the","staple","misfire"],
        ["tray","incomplete","staple","misfire"], ["tray","incomplete"]]
f = BigramCollocationFinder.from_documents(docs)   # no bigrams across comment boundaries
f.apply_freq_filter(2)
f.nbest(BigramAssocMeasures.likelihood_ratio, 5)
# [('staple', 'misfire'), ('tray', 'incomplete')]
```

## Gotchas
- PMI favors rare pairs. Always run `apply_freq_filter` (2-3 for a few hundred comments) before ranking by PMI.
  `likelihood_ratio` behaves better at low counts.
- `from_words` on a concatenated corpus creates bogus bigrams across comment boundaries. Use
  `from_documents` (a list of token lists) instead.
- Filters change the finder **in place** and cannot be undone. Rebuild the finder to try different settings.
- `apply_word_filter` removes the n-gram if **any** word matches. Removing `not` there kills phrases like "not sterile".
  Use the customized STOP set from 02.
- Since `window_size>2` scales the counts, scores are not comparable across window sizes.
- `ngrams()` returns an iterator that can be used up. Wrap it in `list()` if you need it twice.

## Applying this in OR Insight
- Main view: run a bigram/trigram finder per category with `from_documents`, `apply_freq_filter(3)` and the custom STOP word filter,
  then rank by `likelihood_ratio`. This surfaces "staple misfire", "back ordered", "tray incomplete" and "wet pack".
- Show PMI as a secondary "distinctive phrases" list, only after the frequency filter.
- Feed the top collocations back into the `MWETokenizer` gazetteer, after human review, so later counts treat them as one term.
- Run one finder per manufacturer (from ConditionalFreqDist-style grouping) to compare failure phrases between vendors.
- Export `score_ngrams()` results as JSON (`[ngram, score, count from finder.ngram_fd]`) for the frontend.
