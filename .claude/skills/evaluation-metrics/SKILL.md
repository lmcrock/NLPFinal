---
name: evaluation-metrics
description: "Evaluating OR Insight against the hand-labeled gold set: sentiment accuracy and macro-F1 (VADER stock vs tuned), EntityRuler precision/recall/F1 per label, Cohen's kappa. Use when labeling, computing, or reporting metrics."
metadata:
  primary-owners: ["qa-engineer"]
  working-knowledge: ["nltk-expert", "spacy-expert", "data-engineer", "viz-specialist"]
---

# Evaluation metrics

**Primary owner(s):** qa-engineer · **Also used by:** nltk-expert, spacy-expert, data-engineer, viz-specialist

## Rules
- Gold set: 150–200 records, stratified by source and category; two independent annotators; report Cohen's κ for sentiment and adjudicate disagreements.
- Sentiment: accuracy + **macro-F1** (classes pos/neu/neg) + confusion matrix for (a) stock VADER, (b) VADER + OR lexicon.
- Entities: exact-span P/R/F1 per label and micro overall (spaCy `Scorer` / `Example`), plus a lenient overlap score clearly labeled.
- Report per source (MAUDE vs synthetic) and combined; give `n` everywhere.
- Synthetic `gold_*` labels are template-derived — do not mix them with human gold labels without saying so.
- Write results to `site/data/eval.json` (skill `json-contract`).

## References
`docs/01-nltk.md` §3, `docs/03-dataset.md` §5, `knowledge/qa-engineer/03-05*.md`.
