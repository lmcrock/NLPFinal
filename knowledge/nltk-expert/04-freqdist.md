# FreqDist and ConditionalFreqDist (nltk.probability)

Sources:
- https://www.nltk.org/api/nltk.probability.html
- https://www.nltk.org/book/ch02.html (ConditionalFreqDist methods table)
- https://www.nltk.org/howto/collocations.html (FreqDist used for keyword scoring)

Retrieved: 2026-12-01

## FreqDist
`class nltk.probability.FreqDist(samples=None)`, with base class `collections.Counter`.
- The docs describe it as recording "the number of times each outcome of an experiment has occurred". `FreqDist(samples)` "first
  creates an empty frequency distribution, and then calls update with the list samples."
- Because it is a Counter, `fd[x]`, `fd[x] += 1`, `fd.items()`, `fd.most_common(n)`, `fd.update(iterable)`
  and arithmetic all work. `update` and `setdefault` are overridden "to invalidate the cached N".

| Method | Docstring (verbatim / condensed) |
|---|---|
| `N()` | "Return the total number of sample outcomes that have been recorded by this FreqDist." |
| `B()` | number of bins with count > 0; "the same as len(FreqDist)" |
| `freq(sample)` | "count of that sample divided by the total number of sample outcomes ... always real numbers in the range [0, 1]" |
| `hapaxes()` | "Return a list of all samples that occur once (hapax legomena)" |
| `max()` | sample with greatest count; ties: "which sample is returned is undefined"; empty -> `None` |
| `most_common(n)` | inherited from Counter: list of `(sample, count)` sorted by count |
| `r_Nr(bins=None)` / `Nr(r, bins=None)` | frequency-of-frequencies (`r` -> number of samples with count r) |
| `pformat(maxlen=10)` / `pprint(maxlen=10, stream=None)` | string / printed representation |
| `copy()` | returns a FreqDist |
| `tabulate(*args, **kwargs)` | "Tabulate the given samples ... displaying the most frequent sample first. If an integer parameter is supplied, stop after this many samples"; kwargs `samples`, `cumulative` (default False) |
| `plot(*args, title='', cumulative=False, percents=False, show=False, **kwargs)` | "Requires Matplotlib". `show`: "Whether to show the plot, or only return the ax." |

```python
from nltk import FreqDist
toks = ["stapler", "misfire", "stapler", "jammed", "tray", "stapler"]
fd = FreqDist(toks)
fd.most_common(2)   # [('stapler', 3), ('misfire', 1)]  (tie order follows insertion)
fd.N(), fd.B()      # (6, 4)
fd.freq("stapler")  # 0.5
fd.hapaxes()        # ['misfire', 'jammed', 'tray']
fd.tabulate(3)
```

## ConditionalFreqDist
`class nltk.probability.ConditionalFreqDist(cond_samples=None)`, with base class `defaultdict`.
- It is "a function that maps from each condition to the FreqDist for the experiment under that
  condition". `cond_samples` is a "Sequence of (condition, sample) tuples".
- Indexing a new condition creates an empty FreqDist ("ConditionalFreqDist creates a new empty FreqDist
  for that condition").
- `conditions()`: list of conditions accessed. Note that "the frequency distributions for some conditions
  may contain zero sample outcomes".
- `N()`: total outcomes across all conditions.
- `plot(*args, samples=None, title='', cumulative=False, percents=False, conditions=None, show=False, **kwargs)`
- `tabulate(*args, **kwargs)`: kwargs `samples`, `conditions` ("default is all") and `cumulative`.

Docs doctest:
```python
>>> cfdist = ConditionalFreqDist((len(word), word) for word in word_tokenize(sent))
>>> cfdist[3]
FreqDist({'the': 3, 'dog': 2, 'not': 1})
>>> cfdist[3].freq('the')
0.5
```
Book ch02 table: `cfdist[condition][sample]`, `cfdist.tabulate()`, `cfdist.tabulate(samples, conditions)`,
`cfdist.plot()`, `cfdist.plot(samples, conditions)`. Book example:
`cfd.tabulate(conditions=['English', 'German_Deutsch'], samples=range(10), cumulative=True)`.

```python
from nltk import ConditionalFreqDist
pairs = [("Ethicon", "misfire"), ("Ethicon", "jammed"), ("Medtronic", "misfire")]
cfd = ConditionalFreqDist(pairs)
cfd["Ethicon"].most_common(5)
cfd.tabulate(conditions=["Ethicon", "Medtronic"], samples=["misfire", "jammed"])
```

## Gotchas
- `N()` counts tokens and `B()` / `len()` counts types. Don't mix them up when reporting "unique terms".
- `tabulate` and `plot` print to stdout or need matplotlib. In a Netlify build or Pyodide, export
  `most_common()` to JSON and draw the chart in the frontend instead. `plot(show=False)` returns the axes.
- Reading `cfd[x]` for a condition that doesn't exist **creates** it (defaultdict), so `conditions()` grows. Use
  `x in cfd` to check.
- On a large corpus, `hapaxes()` is mostly typos and one-off names. That makes it a good typo detector for `edit_distance`
  normalization, and a bad source of findings.
- `freq()` is relative to `N()` of that distribution. For per-manufacturer rates, use `cfd[m].freq(w)`, not
  the global fd.
- `max()` breaks ties arbitrarily, and the order of tied entries in `most_common` depends on insertion order.

## Applying this in OR Insight
- Build a global `FreqDist` over stopword-filtered, MWE-merged tokens. Its `most_common(25)` feeds the "top complaint terms" chart.
- Build a `ConditionalFreqDist` keyed by category, role, manufacturer or service line. It answers "what do circulators
  complain about versus surgeons" and "top terms per manufacturer".
- Normalize by comment count per condition. Show `cfd[c].freq(w)` or per-100-comments rates, not raw counts.
- Use `hapaxes()` to find misspellings ("metzenbalm") to add to the fuzzy-match map.
- Keyword analysis (collocations howto pattern): score each word of one subgroup against the whole corpus with
  `BigramAssocMeasures.likelihood_ratio(sub[w], (all[w], sub.N()), all.N())` to find the terms most typical of that group.
