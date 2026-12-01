# Classification metrics with scikit-learn

Sources:
- https://scikit-learn.org/stable/modules/model_evaluation.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.classification_report.html
- https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html

Retrieved: 2026-12-01 (docs version 1.9.1; checked locally with scikit-learn 1.9.1)

## Definitions
- `accuracy_score(y_true, y_pred, *, normalize=True, sample_weight=None)` returns "either the fraction (default) or the count (normalize=False) of correct predictions."
- precision = tp / (tp + fp): "the ability of the classifier not to label as positive a sample that is negative".
- recall = tp / (tp + fn): "the ability of the classifier to find all the positive samples".
- F-beta = (1 + β²) · P · R / (β² · P + R). F1 is the case β = 1, where precision and recall count equally.

## Averaging (multiclass, e.g. pos/neu/neg)
- `macro`: "Calculate metrics for each label, and find their unweighted mean. This does not take label imbalance into account." The user guide adds that macro-averaging "will over-emphasize the typically low performance on an infrequent class".
- `micro`: "Calculate metrics globally by counting the total true positives, false negatives and false positives." The user guide adds: "If all labels are included, 'micro'-averaging in a multiclass setting will produce precision, recall and F that are all identical to accuracy." This was checked locally: acc = micro-F1 = 0.667.
- `weighted`: per-label scores averaged by support. This "can result in an F-score that is not between precision and recall."
- `samples`: multilabel only.
- `None`: returns one score per class (an array).
- `binary`: reports only `pos_label`.

## Signatures (checked with `inspect.signature` on 1.9.1)
```python
precision_recall_fscore_support(y_true, y_pred, *, beta=1.0, labels=None, pos_label=1,
    average=None, warn_for=('precision','recall','f-score'), sample_weight=None, zero_division='warn')
f1_score(y_true, y_pred, *, labels=None, pos_label=1, average='binary', sample_weight=None, zero_division='warn')
classification_report(y_true, y_pred, *, labels=None, target_names=None, sample_weight=None,
    digits=2, output_dict=False, zero_division='warn')
cohen_kappa_score(y1, y2, *, labels=None, weights=None, sample_weight=None, replace_undefined_by=nan)
```
- Defaults differ: the `precision_recall_fscore_support` docs text says the default for `average` is 'binary', but the 1.9.1 signature is `average=None` (returns per-class arrays). `f1_score` defaults to `'binary'`. On string labels pos/neu/neg it raises `ValueError: Target is multiclass but average='binary'` (checked locally). Always pass `average=` explicitly.
- `labels`: "By default, all labels in `y_true` and `y_pred` are used in sorted order." Labels missing from the data can be listed and are "assigned" 0 samples.
- `zero_division` accepts `"warn"` (acts like 0 and warns), `0.0`, `1.0` or `np.nan`. "If set to `np.nan`, such values will be excluded from the average." `support` is `None` when `average` is not None.

## classification_report
- Returns a text table, or a dict when `output_dict=True` (`{'label': {'precision','recall','f1-score','support'}, ..., 'accuracy': x, 'macro avg': {...}, 'weighted avg': {...}}`).
- "Micro average ... is only shown for multi-label or multi-class with a subset of classes, because it corresponds to accuracy otherwise". In that case you get an `accuracy` row instead.

## Confusion matrix
- `confusion_matrix(y_true, y_pred, ...)`: "entry i,j ... is the number of observations actually in group i, but predicted to be in group j" (rows = true, columns = predicted).
- `normalize='true'|'pred'|'all'` divides by row sums, column sums or the total.
- Pass `labels=["neg","neu","pos"]` to fix the row and column order.

## Cohen's kappa
- κ = (p_o − p_e) / (1 − p_e).
- The user guide says it "is intended to compare labelings by different human annotators, not a classifier versus a ground truth." Range −1 to 1: "Scores above .8 are generally considered good agreement; zero or lower means no agreement (practically random labels)."
- "The kappa statistic is symmetric, so swapping y1 and y2 doesn't change the value."
- `weights=None|'linear'|'quadratic'`. Weighted kappa suits ordinal labels such as neg < neu < pos.
- `replace_undefined_by` (new in 1.9) sets the value returned when kappa is undefined; an `UndefinedMetricWarning` is also raised.

```python
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix, cohen_kappa_score
L = ["neg", "neu", "pos"]
acc = accuracy_score(gold, pred)
macro_f1 = f1_score(gold, pred, labels=L, average="macro", zero_division=0)
report = classification_report(gold, pred, labels=L, output_dict=True, zero_division=0)
cm = confusion_matrix(gold, pred, labels=L)
kappa = cohen_kappa_score(annotator_a, annotator_b, labels=L)
```

## Gotchas
- Leaving out `average=` either raises an error (`f1_score`) or returns arrays (`precision_recall_fscore_support`).
- On a small gold set a class can have zero predictions, which triggers `UndefinedMetricWarning`. Set `zero_division=0` explicitly and report it.
- Micro-F1 equals accuracy for single-label multiclass, so report macro-F1 too, since it is the informative number.
- Kappa measures annotator agreement. Do not report kappa of VADER against gold as "agreement".
- Turning VADER's compound score into a label needs a threshold. The common ±0.05 cut-off is from VADER's README, not from these sources. Record the threshold in `eval.json`.

## Applying this in OR Insight
- Sentiment eval: compute accuracy and macro-F1 for **VADER stock** and **VADER + OR lexicon** on the same gold sentences, with fixed `labels=["neg","neu","pos"]`.
- Write `classification_report(..., output_dict=True)` and the confusion matrix into `site/data/eval.json` for the Viz panel.
- Inter-annotator agreement: `cohen_kappa_score(a, b)` on the doubly-labeled items. Optionally add `weights="linear"` because the labels are ordinal. Report n and κ.
- Add a pytest guard that macro-F1 with the lexicon is not lower than stock. Mark it xfail if the team decides that is acceptable.
