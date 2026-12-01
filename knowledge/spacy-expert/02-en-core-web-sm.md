# 02 — The `en_core_web_sm` model package

Sources:
- https://spacy.io/models/en (en_core_web_sm section)
- https://spacy.io/usage/models (installation and versioning)
- https://spacy.io/api/top-level (`spacy.explain`)

Retrieved: 2026-12-01 (through the Firecrawl scraper). Local check: spaCy 3.8.18, en_core_web_sm 3.8.0.

## Model card (quoted from spacy.io/models/en)
| Field | Value |
|---|---|
| Language | en English |
| Type | core: Vocabulary, syntax, entities |
| Genre | web: written text (blogs, news, comments) |
| Size | sm, **12 MB** (the installed package folder is about 15.2 MB on disk, measured locally) |
| Components | tok2vec, tagger, parser, senter, attribute_ruler, lemmatizer, ner |
| Pipeline (active) | tok2vec, tagger, parser, attribute_ruler, lemmatizer, ner |
| Vectors | 0 keys, 0 unique vectors (0 dimensions): **no word vectors** |
| Sources | OntoNotes 5; ClearNLP Constituent-to-Dependency Conversion; WordNet 3.0 |
| License / Author | MIT / Explosion |

### Accuracy (as listed on the page)
| Metric | Value |
|---|---|
| TOKEN_ACC / P / R / F | 1.00 |
| TAG_ACC (fine-grained `Token.tag`) | 0.97 |
| SENTS_P / R / F | 0.92 / 0.89 / 0.91 |
| DEP_UAS / DEP_LAS | 0.92 / 0.90 |
| ENTS_P / R / F | 0.84 / 0.84 / 0.84 |

*Unverified:* the scraped section did not state which package version these figures are for (the page shows the current 3.x release). The scores are on OntoNotes-style news and web text, **not** clinical or OR text. Expect lower scores on our data.

### Label scheme
- **ner (18 labels; verified locally with `nlp.get_pipe("ner").labels`):** CARDINAL, DATE, EVENT, FAC, GPE, LANGUAGE, LAW, LOC, MONEY, NORP, ORDINAL, ORG, PERCENT, PERSON, PRODUCT, QUANTITY, TIME, WORK_OF_ART.
- **parser (45 labels):** ROOT, acl, acomp, advcl, advmod, agent, amod, appos, attr, aux, auxpass, case, cc, ccomp, compound, conj, csubj, csubjpass, dative, dep, det, dobj, expl, intj, mark, meta, neg, nmod, npadvmod, nsubj, nsubjpass, nummod, oprd, parataxis, pcomp, pobj, poss, preconj, predet, prep, prt, punct, quantmod, relcl, xcomp.
- **tagger:** Penn Treebank tags (`NN`, `NNS`, `NNP`, `VBD`, `JJ`, ...). `Token.pos_` gives Universal POS (`NOUN`, `VERB`, `ADJ`, ...), mapped by `attribute_ruler`.

`spacy.explain(term)` returns the description, or `None` (with warning W118) if the term is unknown. Verified:
```python
spacy.explain("ORG")      # 'Companies, agencies, institutions, etc.'
spacy.explain("PRODUCT")  # 'Objects, vehicles, foods, etc. (not services)'
spacy.explain("FAC")      # 'Buildings, airports, highways, bridges, etc.'
spacy.explain("amod")     # 'adjectival modifier'
spacy.explain("INSTRUMENT")  # None  (our custom labels are not in the glossary)
```

## Installing
From spacy.io/usage/models:
```bash
python -m spacy download en_core_web_sm          # installs via pip into site-packages
pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.0.0/en_core_web_sm-3.0.0-py3-none-any.whl   # docs example URL
pip install $(spacy info en_core_web_sm --url)    # resolve the URL for the installed version
```
requirements.txt with a direct link (docs example, using 3.7.1):
```text
spacy>=3.0.0,<4.0.0
en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl
```
Verified for our version: `python -m spacy info en_core_web_sm --url` prints
`https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl`.

## Version compatibility
- Docs: "All pipeline packages are versioned and specify their spaCy dependency." Verified: `nlp.meta["spacy_version"] == ">=3.8.0,<3.9.0"`. Model 3.8.x needs spaCy 3.8.x, so the **major.minor versions must match**.
- `python -m spacy validate` checks installed packages against the compatibility table. Verified output:
  `en_core_web_sm   >=3.8.0,<3.9.0   3.8.0   ✔`. Note that it downloads the compatibility table, so it needs network access.

## Gotchas
- `python -m spacy download` calls pip at runtime and contacts GitHub. In CI (Netlify), a **pinned wheel URL in requirements.txt** is more reproducible and is cached with the other dependencies.
- No word vectors: `Token.similarity` and `Doc.similarity` are meaningless with `sm` (they would need `md`/`lg`).
- The model knows nothing about OR terminology. Verified: "a **Kelly** clamp" gives `Kelly` → `PERSON`. That is why the EntityRuler goes before `ner` (see 05).
- `senter` is shipped but disabled (see 01).
- Lemmas depend on POS: "dull" standing alone was tagged NOUN in a fragment test. Check lemmas in full sentences.

## Applying this in OR Insight
- Pin `spacy==3.8.*` (or exact `3.8.18`) **and** the 3.8.0 wheel URL in the build `requirements.txt`. Run `python -m spacy validate` as a build sanity step if the network allows it.
- Keep only useful stock labels: `ORG` (a possible manufacturer when the ruler misses it), `PRODUCT`, `CARDINAL`, `DATE`, `TIME`, `QUANTITY`. Treat `PERSON` hits on eponymous instruments (Kelly, Metzenbaum, DeBakey, Allis) as suspicious.
- Mention the 0.84 NER F-score (general web text) in the presentation as the baseline, and explain why domain rules are needed.
- Use `sm`, not `md`/`lg`: no vectors are needed, and the build stays small.
