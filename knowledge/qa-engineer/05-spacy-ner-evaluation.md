# Evaluating the spaCy EntityRuler: Scorer, Example, `spacy evaluate`

Sources:
- https://spacy.io/api/scorer
- https://spacy.io/api/example
- https://spacy.io/api/cli#evaluate (the page now documents it under `benchmark accuracy`)

Retrieved: 2026-12-01. Checked locally with spaCy 3.8.18 using `spacy.blank("en")` and an `entity_ruler`.

## Example
- `Example(predicted: Doc, reference: Doc, *, alignment=None)`. `predicted` is "The document containing (partial) predictions" and `reference` is "The document containing gold-standard annotations". If `alignment` is None, it is built from the words in both docs.
- `Example.from_dict(predicted_doc, example_dict)` takes gold annotations as a dict in the training format, for example `{"entities": [(start_char, end_char, "LABEL"), ...]}`.
- `ex.get_aligned_ner()` returns BILUO tags aligned to the predicted tokens. `ex.to_dict()` returns the reference annotation.

## Scorer
- `Scorer(nlp=None, default_lang='xx', default_pipeline=(...), **cfg)` (signature checked locally).
- `Scorer.score(examples, *, per_component=False)`: "Calculate the scores for a list of Example objects using the scoring methods provided by the components in the pipeline."
- `Scorer.score_spans(examples, attr, *, getter=getattr, has_annotation=None, labeled=True, allow_overlap=False)`:
  - Returns `{attr}_p`, `{attr}_r`, `{attr}_f`, `{attr}_per_type`.
  - `labeled=False`: "two spans will be considered equal if their start and end match, irrespective of their label."
  - `allow_overlap=False`: "the alignment will automatically resolve conflicts."
- `spacy.scorer.get_ner_prf(examples)`: "Compute micro-PRF and per-entity PRF scores."
- `nlp.evaluate(examples)` runs the pipeline on the examples and scores them. This was checked locally; it returns `ents_per_type`.

```python
import spacy
from spacy.training import Example
from spacy.scorer import Scorer

examples = [Example.from_dict(nlp(rec["text"]), {"entities": rec["entities"]}) for rec in gold]
scores = Scorer().score(examples)          # or: nlp.evaluate(examples)  (re-runs the pipeline)
scores["ents_p"], scores["ents_r"], scores["ents_f"], scores["ents_per_type"]
# ents_per_type -> {"INSTRUMENT": {"p":..,"r":..,"f":..}, "SUPPLY": {...}, ...}
```

## Exact-span semantics (checked locally)
Text: "The Kelly clamp jaw broke and the suture snapped."; ruler predicts INSTRUMENT "Kelly clamp" (4,15) and SUPPLY "suture" (34,40).
- Gold matches exactly: `ents_p = ents_r = ents_f = 1.0`.
- Gold INSTRUMENT is "Kelly clamp jaw" (4,19), and gold labels "suture" EQUIPMENT: all scores 0.0. A **partial overlap counts as both a false positive and a false negative**, and a correct span with the wrong label also scores 0.
- The same example with `score_spans(..., labeled=False)` gives P = R = F = 0.5 (the span boundaries of "suture" match).
- Gold offsets that do not fall on token boundaries, for example (5,15): `UserWarning [W030] Some entities could not be aligned ... Misaligned entities ('-') will be ignored`. The gold entity is **dropped**: `reference.ents == ()` and the aligned tags contain `None`.
- No gold and no predicted entities at all: `ents_p` and `ents_f` come back `None`, not 0.

## CLI: `spacy evaluate` / `spacy benchmark accuracy`
- Docs: "The `evaluate` subcommand is superseded by `spacy benchmark accuracy`. `evaluate` is provided as an alias". `python -m spacy evaluate --help` still works on 3.8.18.
```bash
python -m spacy benchmark accuracy MODEL DATA.spacy --output metrics.json [--gold-preproc] [--gpu-id -1] \
    [--displacy-path DIR --displacy-limit 25] [--per-component] [--spans-key sc] [--code funcs.py]
```
- MODEL is a "loadable spaCy pipeline (package name or path)". DATA must be in the binary `.spacy` (DocBin) format.
- `--output` writes a metrics JSON; "If not set, no metrics will be exported".
- `--per-component` (v3.6+) is "only applicable when an output JSON file is specified" (from `--help`).
- `--gold-preproc` uses gold sentences and tokens, which "may reduce runtime accuracy due to train/test skew".
- Using it here would require `nlp.to_disk()` of the OR pipeline plus a DocBin of gold docs. The Python `Scorer` route is simpler.

## Gotchas
- Scoring is strict exact match on (start token, end token, label). Annotators who include "jaw", "set" or "the" in a span reduce the ruler's scores. The labeling guide must pin span-boundary rules: head noun phrase only, no determiners.
- Gold char offsets must align with **the same tokenizer and the same text** the pipeline sees. ALL CAPS sentence-casing or redaction stripping that changes length shifts the offsets. Label the normalized text, or map the offsets.
- Check for W030 warnings and fail the test if any appear (`pytest -W error::UserWarning` or `pytest.warns`). Otherwise gold entities silently disappear and recall looks inflated.
- Handle `None` scores before writing JSON or comparing.
- `ents_per_type` only lists labels seen in gold or predictions.

## Applying this in OR Insight
- Store gold entities as `(start_char, end_char, label)` on the **normalized** text in `gold_labels.jsonl`, for the labels INSTRUMENT, SUPPLY, EQUIPMENT and MANUFACTURER.
- `tests/test_eval.py`: build Examples with the session `nlp` fixture, assert there are no W030 warnings, and write `ents_p/r/f` and `ents_per_type` to `site/data/eval.json`.
- Report strict scores, and also `labeled=False` (boundary-only) scores so label confusions can be separated from boundary errors.
- Unit-test the ruler with exact spans: "Mayo scissors" lemma and plural handling, "OR 4" not tagged as an entity, ALL CAPS MAUDE text still matched after sentence-casing.
