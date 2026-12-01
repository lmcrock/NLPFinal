# QA / evaluation engineer: knowledge notes

Reference notes for the QA agent of OR Insight. Role definition: `docs/expert-roster.md` §9. Gold-set plan: `docs/03-dataset.md` §5.
Retrieved: 2026-12-01. Facts come from official docs. Behaviour was checked locally where noted (pytest 9.1.1, scikit-learn 1.9.1, spaCy 3.8.18, nltk 3.10.4).

## Read order
1. [01-pytest-basics.md](01-pytest-basics.md): discovery, asserts, session fixtures for spaCy, parametrize, skip/xfail, markers, CLI flags.
2. [03-classification-metrics.md](03-classification-metrics.md): accuracy, P/R/F1, macro vs micro vs weighted averaging, confusion matrix, Cohen's κ (sklearn).
3. [04-nltk-metrics.md](04-nltk-metrics.md): NLTK set-based scores, `AnnotationTask` κ/α, `ConfusionMatrix`.
4. [05-spacy-ner-evaluation.md](05-spacy-ner-evaluation.md): `Example`, `Scorer`, `ents_p/r/f/per_type`, exact-span semantics, `spacy evaluate`.
5. [02-playwright-python.md](02-playwright-python.md): pytest-playwright smoke test of the Deploy Preview, including the wait for Pyodide.

## Sources
- pytest:
  - https://docs.pytest.org/en/stable/getting-started.html
  - https://docs.pytest.org/en/stable/how-to/fixtures.html
  - https://docs.pytest.org/en/stable/how-to/parametrize.html
  - https://docs.pytest.org/en/stable/how-to/skipping.html
  - https://docs.pytest.org/en/stable/how-to/mark.html
  - https://docs.pytest.org/en/stable/how-to/assert.html
- Playwright:
  - https://playwright.dev/python/docs/intro
  - https://playwright.dev/python/docs/locators
  - https://playwright.dev/python/docs/test-assertions
  - https://playwright.dev/python/docs/test-runners
  - https://playwright.dev/python/docs/api/class-page
- scikit-learn:
  - https://scikit-learn.org/stable/modules/model_evaluation.html
  - https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html
  - https://scikit-learn.org/stable/modules/generated/sklearn.metrics.classification_report.html
  - https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html
- NLTK:
  - https://www.nltk.org/api/nltk.metrics.html
  - https://www.nltk.org/api/nltk.metrics.scores.html
  - https://www.nltk.org/api/nltk.metrics.agreement.html
  - https://www.nltk.org/howto/metrics.html
- spaCy:
  - https://spacy.io/api/scorer
  - https://spacy.io/api/example
  - https://spacy.io/api/cli#evaluate

## Must-have OR Insight test cases (from docs/expert-roster.md §9)
- [ ] "OR 4" vs. "or" (the room name is kept and handled before lowercasing; the conjunction is not)
- [ ] Negation ("did not fire")
- [ ] ALL CAPS MAUDE text
- [ ] "scissors" lemma
- [ ] Mixed-sentiment "…but…" comments
- [ ] **Live (Pyodide) and build outputs agree** on the same input
- [ ] No PHI-like patterns in the dataset

## Key cross-cutting takeaways
- Load spaCy once with `@pytest.fixture(scope="session")` in `tests/conftest.py`.
- Always pass `average=` and `labels=` to sklearn metrics. `f1_score` defaults to `'binary'` and raises on pos/neu/neg.
- Report macro-F1 alongside accuracy, because micro-F1 equals accuracy for single-label multiclass.
- Cohen's κ is for annotator agreement, not for model against gold. NLTK and sklearn give the same κ for two coders.
- spaCy NER scoring is exact span + label. Partial overlaps score 0, and misaligned gold offsets are silently dropped with warning W030, so fail tests on W030.
- In Playwright, wait for an explicit "ready" UI state with a long `expect(..., timeout=)`. The defaults are 5 s for expect and 30 s for goto, and `networkidle` is discouraged.
