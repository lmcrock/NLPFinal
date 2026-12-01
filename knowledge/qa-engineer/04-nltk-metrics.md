# NLTK metrics: scores, agreement, ConfusionMatrix

Sources:
- https://www.nltk.org/api/nltk.metrics.html
- https://www.nltk.org/api/nltk.metrics.scores.html
- https://www.nltk.org/api/nltk.metrics.agreement.html
- https://www.nltk.org/howto/metrics.html

Retrieved: 2026-12-01. Checked locally with nltk 3.10.4. The project pins 3.9.4; these APIs are long-standing, but the 3.9.4 behaviour was not checked separately.

## Package contents (`nltk.metrics`)
Submodules:
- `scores` (accuracy, precision, recall, f_measure, log_likelihood, approxrand)
- `agreement` (AnnotationTask)
- `confusionmatrix` (ConfusionMatrix)
- `distance` (edit_distance, binary_distance, jaccard_distance, masi_distance, interval_distance, ...)
- `association`, `segmentation`, `spearman`, `paice`, `aline`

The howto imports everything with `from nltk.metrics import *`.

## nltk.metrics.scores
- `accuracy(reference, test)` takes **lists**. It is "the fraction of corresponding values that are equal". Raises `ValueError` if the lengths differ.
- `precision(reference, test)` takes **sets**: card(ref ∩ test)/card(test). "If `test` is empty, then return None."
- `recall(reference, test)` takes **sets**: card(ref ∩ test)/card(ref). "If `reference` is empty, then return None."
- `f_measure(reference, test, alpha=0.5)` computes 1/(alpha/p + (1−alpha)/r). "If either `reference` or `test` is empty, then `f_measure` returns None."
- Checked locally:
  - `precision(set(), set())` gives `None`.
  - `recall({1}, set())` gives `0.0`.
  - `f_measure({1}, set())` gives `None`.

Howto example:
```python
>>> reference = 'DET NN VB DET JJ NN NN IN DET NN'.split()
>>> test      = 'DET VB VB DET NN NN NN IN DET NN'.split()
>>> accuracy(reference, test)                # 0.8
>>> precision(set(reference), set(test))     # 1.0   (sets lose position/counts!)
```

Entity spans as sets (the natural fit for exact-match NER P/R/F):
```python
gold = {(doc_id, 4, 15, "INSTRUMENT"), (doc_id, 34, 40, "SUPPLY")}
pred = {(doc_id, 4, 15, "INSTRUMENT")}
precision(gold, pred), recall(gold, pred), f_measure(gold, pred)   # 1.0, 0.5, 0.667
```

## nltk.metrics.agreement.AnnotationTask
- Data format: a list of `(coder, item, label)` triples.
- Constructor: `AnnotationTask(data=None, distance=binary_distance)`.
- Methods and the papers they cite (from the docstrings):
  - `kappa()`: Cohen 1960, "Averages naively over kappas for each coder pair."
  - `multi_kappa()`: Davies and Fleiss 1982.
  - `alpha()`: Krippendorff 1980.
  - `pi()`: Scott 1955, here multi-pi.
  - `S()`: Bennett, Albert and Goldstein 1954.
  - `weighted_kappa()`: Cohen 1968.
  - `Ao(c1, c2)`: "Observed agreement between two coders on all items."
  - `avg_Ao()`.
  - `kappa_pairwise(c1, c2)`.
```python
from nltk.metrics.agreement import AnnotationTask
data = [("A", i, l) for i, l in enumerate(labels_a)] + [("B", i, l) for i, l in enumerate(labels_b)]
t = AnnotationTask(data=data)
t.kappa(), t.alpha(), t.Ao("A", "B")
```
- Checked locally on 6 items: NLTK `kappa()` = 0.4545 and sklearn `cohen_kappa_score` = 0.4545, so the two agree for two coders. `alpha()` gave 0.5.

## ConfusionMatrix
- `ConfusionMatrix(reference, test, sort_by_count=False)` takes lists of equal length. Printing it shows "(row = reference; col = test)" with the diagonal in `<n>`.
- `cm.precision(label)`, `cm.recall(label)`, `cm.f_measure(label, alpha=0.5)`.
- `cm.pretty_format(show_percents=False, values_in_chart=True, truncate=None, sort_by_count=False)`.
- `cm.evaluate(alpha=0.5, truncate=None, sort_by_count=False)` returns a per-tag Prec./Recall/F-measure table as a string. Both signatures were checked locally with `inspect.signature`.
- Howto example: for "e", TP = 6, FN = 3, so recall = 0.667. FP = 1, so precision = 0.857 and F = 0.75.

## Gotchas
- `precision`, `recall` and `f_measure` need **sets**. Passing lists does not do positional comparison. Turning label lists into sets (as the howto does) only measures which labels appear at all, which is wrong for sentiment evaluation. Use `accuracy` or sklearn for per-item labels.
- The `None` returns propagate into arithmetic and JSON. Map `None` to 0.0 or `null` on purpose.
- `AnnotationTask.kappa()` averages over coder **pairs**. For more than 2 coders, prefer `multi_kappa()` or `alpha()`.
- Item ids must line up across coders. If an item is missing for one coder, the item set used for agreement changes.

## Applying this in OR Insight
- Use `nltk.metrics.agreement.AnnotationTask` or sklearn for κ, and report which one in `eval.json`. They give the same value for two coders.
- For entity agreement between annotators, compute set-based P/R/F over `(record_id, start, end, label)` tuples, with annotator A as reference and B as test. This is a common proxy, because κ is awkward for spans.
- `ConfusionMatrix(gold, pred).evaluate()` gives a quick readable table in the test log. Use sklearn for the numbers written to the site.
- The Pyodide live analyzer has NLTK but not sklearn. If the evaluation ever runs in the browser, these NLTK functions are the option.
