---
name: synthetic-data-generation
description: "Generating realistic, reproducible synthetic OR staff feedback with templates, slot filling and controlled noise. Use when writing make_synthetic.py, templates, or sampling the gold set."
metadata:
  primary-owners: ["data-engineer"]
  working-knowledge: ["qa-engineer"]
---

# Seeded synthetic feedback

**Primary owner(s):** data-engineer · **Also used by:** qa-engineer

## Rules
- `random.Random(42)`; same seed ⇒ byte-identical `data/synthetic/feedback.jsonl`.
- Schema per `docs/03-dataset.md` §3 incl. `is_synthetic: true`, `gold_sentiment`, `gold_issue`, `item_id` (canonical id).
- Templates: negative / positive / mixed ("…but…") / workflow; slots from skill `surgical-domain-vocabulary`; manufacturers fictional only.
- Noise (probabilistic): abbreviations, negation, CAPS/"!!!", 1–3% typos, length 3 words → 3 sentences, ~10% no gazetteer item.
- Balance ≈ 50% neg / 25% pos / 25% neutral-mixed; rating 1–5 correlated with intended polarity plus noise.
- Volume 1,000–2,000. Gold set: 150–200 stratified (½ MAUDE, ½ synthetic) written to `data/gold/sample.jsonl` for labeling.
- Run the PHI scan (skill `data-ethics-privacy`) on output; fail the script if it hits.

## References
`docs/03-dataset.md` §3, §5.
