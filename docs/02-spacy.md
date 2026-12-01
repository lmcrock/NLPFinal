# 02 — What spaCy Does Best in OR Insight

> Scope: the parts of the OR Insight pipeline that **spaCy** should own. NLTK's part is in [01-nltk.md](01-nltk.md).
> Research date: 2026-11-30.

## TL;DR

spaCy provides the **linguistic structure**: *what* each comment is about and *how the words relate*.

| Job | spaCy tool | Output in OR Insight |
|---|---|---|
| Named entities (general) | Pretrained `ner` in `en_core_web_sm` | `ORG` (manufacturers), `PRODUCT`, `CARDINAL`, `DATE`, `TIME`, `QUANTITY` |
| **Custom surgical entities** | `entity_ruler` (rule-based, added **before** `ner`) and `PhraseMatcher` | `INSTRUMENT`, `SUPPLY`, `EQUIPMENT`, `MANUFACTURER`, `ISSUE` |
| Noun chunks | `doc.noun_chunks` | Candidate aspects: "the new staple cartridges", "the C-arm monitor" |
| Lemmas | `token.lemma_` | "jammed / jams / jamming" → `jam` for issue counts |
| Dependency parsing | `token.dep_`, `token.head`, `token.children` | Links each opinion to its target: *dull* → *scissors*, *not firing* → *stapler* |
| Pattern rules | `Matcher` on `LEMMA` / `LOWER` / `POS` | Issue types: misfire, jam, tear, leak, missing, delay, wet pack |
| Visualization | `displacy.render(..., style="ent"/"dep")` | Static HTML snippets built at build time and shown on Netlify |

**Model choice:** `en_core_web_sm` (about 13 MB; pipeline: `tok2vec, tagger, parser, attribute_ruler, lemmatizer, ner`). It is small and fast, so the Netlify build stays quick. `en_core_web_md` / `lg` add word vectors (for similarity) but are much larger, and the benefit is small here.

Optional: **scispaCy** (`en_core_sci_sm`) is trained on biomedical text. Its releases pin specific spaCy versions, so only adopt it if the versions line up. It is not required.

---

## 1. Pipeline setup

```python
import spacy
nlp = spacy.load("en_core_web_sm")
ruler = nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True})
ruler.from_disk("data/patterns/or_patterns.jsonl")   # shared gazetteer, see §2
print(nlp.pipe_names)
# ['tok2vec', 'tagger', 'parser', 'attribute_ruler', 'lemmatizer', 'entity_ruler', 'ner']
```

- `before="ner"` lets the domain rules win. The statistical NER still labels whatever the rules miss (for example a brand-new company name as `ORG`).
- For batch speed use `nlp.pipe(texts, batch_size=256)`. Disable unused components when only some outputs are needed.
- Save the full pipeline with `nlp.to_disk("models/or_insight_nlp")` so the build is reproducible.

## 2. Custom recognition: instruments, supplies, equipment, manufacturers

The stock model won't tag "Metzenbaum scissors" or "lap sponge". A **gazetteer plus EntityRuler** is the right tool for a course project: transparent, testable and no training data needed.

### Entity label scheme

| Label | Meaning | Examples (generic names) |
|---|---|---|
| `INSTRUMENT` | Reusable hand instruments and devices held by the surgeon or scrub | Kelly clamp, hemostat, Mayo scissors, Metzenbaum scissors, Allis clamp, Babcock clamp, DeBakey forceps, Adson forceps, needle driver, scalpel, #10 blade, Richardson retractor, Deaver retractor, Weitlaner retractor, Balfour retractor, trocar, laparoscopic grasper, linear stapler, circular stapler, skin stapler, electrosurgical pencil / Bovie pencil, suction tip / Yankauer |
| `SUPPLY` | Disposables and consumables | suture, staple cartridge / reload, lap sponge / lap pad, Raytec, drape, gown, gloves, Foley catheter, grounding pad / dispersive pad, mesh, specimen bag, irrigation, bone wax, hemostatic agent, sharps container |
| `EQUIPMENT` | Capital equipment and room systems | OR table, C-arm, insufflator, electrosurgical generator / ESU, light source, camera tower, monitor, surgical robot, tourniquet, suction canister, warming blanket, autoclave / sterilizer, microscope, headlight |
| `MANUFACTURER` | Device makers and distributors | Real data: names as they appear in FDA records (for example `manufacturer_d_name`). Synthetic data: **fictional** names (see [03](03-dataset.md)). |
| `ISSUE` *(optional, via Matcher)* | Failure or workflow problem phrases | misfire, jammed, dull, frayed, torn, leaking, wet pack, missing instrument, incomplete tray, back ordered, expired, bioburden, delay, turnover |

> Brand names such as Vicryl, Prolene, LigaSure, Harmonic and Bair Hugger are **trademarks of real companies**. Recognizing them in real FDA text is fine. Don't invent negative synthetic feedback about real brands (see [03](03-dataset.md#ethics-and-safety-rules)).

### Pattern file (`or_patterns.jsonl`): one source of truth for both libraries

```jsonl
{"label": "INSTRUMENT", "pattern": [{"LOWER": "metzenbaum"}, {"LOWER": {"IN": ["scissors", "scissor"]}, "OP": "?"}], "id": "metzenbaum_scissors"}
{"label": "INSTRUMENT", "pattern": [{"LOWER": "metz"}], "id": "metzenbaum_scissors"}
{"label": "INSTRUMENT", "pattern": [{"LOWER": {"IN": ["kelly", "kelley"]}}, {"LEMMA": {"IN": ["clamp", "hemostat"]}, "OP": "?"}], "id": "kelly_clamp"}
{"label": "INSTRUMENT", "pattern": [{"LOWER": {"IN": ["linear", "circular", "skin"]}}, {"LEMMA": "stapler"}], "id": "stapler"}
{"label": "INSTRUMENT", "pattern": [{"LOWER": "bovie"}, {"LOWER": {"IN": ["pencil", "tip"]}, "OP": "?"}], "id": "esu_pencil"}
{"label": "SUPPLY",     "pattern": [{"LOWER": "staple"}, {"LEMMA": {"IN": ["cartridge", "reload"]}}], "id": "staple_cartridge"}
{"label": "SUPPLY",     "pattern": [{"LOWER": "lap"}, {"LEMMA": {"IN": ["sponge", "pad"]}}], "id": "lap_sponge"}
{"label": "EQUIPMENT",  "pattern": [{"LOWER": "c"}, {"ORTH": "-"}, {"LOWER": "arm"}], "id": "c_arm"}
{"label": "EQUIPMENT",  "pattern": [{"LOWER": "c-arm"}], "id": "c_arm"}
{"label": "EQUIPMENT",  "pattern": [{"LOWER": "insufflator"}], "id": "insufflator"}
{"label": "MANUFACTURER", "pattern": "Northbeam Surgical", "id": "northbeam"}
```

Notes:
- Careful with `LEMMA` on plural-only nouns: `en_core_web_sm` lemmatizes "scissors" → "scissor", so match these with `LOWER` + `IN` lists.
- Use **token patterns on `LOWER` / `LEMMA`** so case and plurals don't matter. This matters for ALL CAPS MAUDE narratives (§6).
- The `id` field gives each entity a **canonical name** (`ent.ent_id_`), so "metz", "Metzenbaum" and "Metzenbaum scissors" all count as one item on the dashboard.
- For long lists (hundreds of device names from FDA classification data, see [03](03-dataset.md)), use `PhraseMatcher(nlp.vocab, attr="LOWER")`. It is faster than token patterns.
- The same JSONL is exported to a simple `{phrase: (label, id)}` JSON at build time. The **in-browser NLTK version** reuses it through `MWETokenizer` ([04](04-netlify-architecture.md)).

### Upgrade path (stretch goal)

If rule coverage plateaus, use the ruler's output plus hand corrections as silver/gold data and train a statistical NER with `spacy train` (config from `spacy init config`). This is optional; the rule-based ruler is defensible on its own and easier to explain in a presentation.

## 3. Noun chunks: aspect discovery

```python
doc = nlp("The new staple cartridges kept misfiring and the C-arm monitor was flickering.")
[c.text for c in doc.noun_chunks]
# ['The new staple cartridges', 'the C-arm monitor']
```

Use noun chunks to:
1. **Find aspects that the gazetteer missed.** Count chunk root lemmas across the corpus. Frequent unknown roots ("cautery", "positioner", "headlamp") are candidates for new patterns.
2. Report a **clean aspect phrase** on the dashboard (strip determiners with `chunk.root` plus left children that are adjectives or compounds).

## 4. Lemmas: grouping issue mentions

```python
ISSUE_LEMMAS = {"jam", "misfire", "break", "tear", "leak", "fray", "dull", "crack", "overheat",
                "malfunction", "fail", "expire", "contaminate", "delay", "miss", "backorder"}
issues = [t.lemma_ for t in doc if t.lemma_.lower() in ISSUE_LEMMAS]
```

"jammed", "jamming" and "jams" all count as **jam**. **Caveat (verified with sm 3.8.0):** lemmas follow the predicted POS, so "jammed" tagged as an adjective stays `jammed`. Match issue words on `LEMMA` **or** a `LOWER` list of inflected forms, so issue counts are accurate. This beats NLTK's `WordNetLemmatizer`, which needs a POS tag supplied by hand.

## 5. Dependency parsing: aspect-based sentiment

This is the core of the project: **NLTK VADER scores the opinion, spaCy finds what the opinion is about.**

Patterns to extract (`aspect`, `opinion`, `negated`):

| Construction | Example | Dependency route |
|---|---|---|
| Adjective modifier | "**dull** Mayo **scissors**" | opinion `amod` → head = aspect |
| Copular predicate | "the **clamp** was **loose**" | aspect `nsubj` ← verb → `acomp` opinion |
| Verb as opinion | "the **stapler** **misfired**" | aspect `nsubj` of opinion verb |
| Passive / object | "we **love** the new **drapes**" | opinion verb → `dobj` aspect |
| Negation | "the gown did **not** tear" | `neg` child on the opinion → flip / dampen |
| Coordination | "**cheap** and **flimsy** **gowns**" | `conj` of an `amod` shares its head |

```python
def aspect_opinions(doc):
    pairs = []
    for tok in doc:
        neg = any(c.dep_ == "neg" for c in tok.children)
        if tok.dep_ == "amod":                                    # dull scissors
            pairs.append((tok.head, tok, neg))
        elif tok.dep_ == "acomp":                                  # clamp was loose
            subj = [c for c in tok.head.children if c.dep_ in ("nsubj", "nsubjpass")]
            neg = neg or any(c.dep_ == "neg" for c in tok.head.children)
            pairs += [(s, tok, neg) for s in subj]
        elif tok.pos_ == "VERB":                                   # stapler misfired / love drapes
            subj = [c for c in tok.children if c.dep_ in ("nsubj", "nsubjpass")]
            obj = [c for c in tok.children if c.dep_ in ("dobj", "attr")]
            pairs += [(a, tok, neg) for a in (obj or subj)]
        if tok.dep_ == "conj" and tok.head.dep_ == "amod":         # cheap and flimsy gowns
            pairs.append((tok.head.head, tok, neg))
    return pairs

# Post-filters (needed in practice, see verified output below):
#  - keep only opinion tokens whose POS is ADJ or VERB and that are NOT inside an entity span
#    (otherwise "Northbeam Surgical drapes" yields the false pair drapes←Surgical)
#  - skip light verbs (get, keep, have, make, use, do) as opinions; follow their xcomp instead
#    ("kept misfiring" → opinion = misfiring)
#  - drop pairs whose aspect is a pronoun (we, it, they) unless coreference is added
#
# Verified with spacy 3.8 + en_core_web_sm 3.8.0 (2026-12-01):
#  "The clamp was loose and the linear stapler misfired."  → (clamp, loose), (stapler, misfired)
#  "Love the Northbeam Surgical drapes but the Metzenbaum scissors were dull."
#                                                          → (drapes, Love), (scissors, dull)
#  "We got cheap and flimsy gowns again."                  → (gowns, cheap), (gowns, flimsy)
#  "The Bovie pencil did not work."                        → (pencil, work, negated=True)

# Score each opinion word with the tuned VADER (from doc 01) and expand the aspect
# token to its entity span (if inside an INSTRUMENT/SUPPLY/EQUIPMENT ent) or noun chunk.
```

Scoring: `score = sia.polarity_scores(opinion_phrase)["compound"]`, where `opinion_phrase` is the opinion token plus its `advmod`/`neg` children ("not very sharp"). Aggregate per canonical entity id → "Metzenbaum scissors: 14 mentions, mean −0.42, top issue: dull".

**Fallback:** if no dependency pair is found in a sentence, assign the sentence's VADER compound score to every entity in that sentence. This is simple, robust, and covers short comments like "Bovie pad again!!".

## 6. Practical spaCy notes for this data

- **ALL CAPS text (FDA MAUDE):** the statistical tagger, parser and NER all do worse on all-caps input. Use a sentence-case version of the text for spaCy (`text.capitalize()` per sentence, or `.lower()` then rely on `LOWER` patterns). Keep `text_raw` for display.
- **Boilerplate in MAUDE** ("IT WAS REPORTED THAT…", "THE DEVICE WAS NOT RETURNED FOR EVALUATION") inflates counts. Strip known boilerplate with a `Matcher` or regex list before frequency analysis.
- **Speed:** `en_core_web_sm` processes thousands of short comments per minute on CPU. A few thousand documents easily fit inside Netlify's build time limit ([04](04-netlify-architecture.md)).
- **Versions:** pin `spacy==3.8.*` and the matching model version (`en_core_web_sm` 3.8.x) in `requirements.txt`. Install the model at build time with `python -m spacy download en_core_web_sm` or a pinned wheel URL from `github.com/explosion/spacy-models/releases`.
- **displaCy at build time:** `displacy.render(doc, style="ent", page=False)` returns HTML, and the `options={"ents": [...], "colors": {...}}` setting colours the custom labels. Pre-render example comments into static HTML so the deployed site can show spaCy output **without running spaCy in production**.

## 7. Division of labor recap (NLTK × spaCy)

```
raw comment
   │
   ├─ normalize (shared: OR→operating_room, redactions, abbreviations)
   │
   ├─ spaCy: sentence split, entities (ruler + ner), noun chunks, lemmas, dependency pairs
   │
   ├─ NLTK: VADER per sentence & per opinion phrase (with OR lexicon)
   │
   ├─ NLTK: tokens → stopwords → FreqDist / ConditionalFreqDist / collocations
   │
   └─ merge → per-comment JSON {entities, aspects[{entity_id, opinion, score}], sentence_scores, issues}
              → corpus JSON {top_terms, collocations, entity_sentiment, issue_counts, by_role, by_manufacturer}
```

## Sources

- spaCy rule-based matching and EntityRuler: https://spacy.io/usage/rule-based-matching
- spaCy linguistic features (noun chunks, dependency parse, lemmatization): https://spacy.io/usage/linguistic-features
- spaCy English models and pipeline components: https://spacy.io/models/en
- spaCy models releases (pinned wheels): https://github.com/explosion/spacy-models
- displaCy visualizer: https://spacy.io/usage/visualizers
- spaCy training (`spacy train`): https://spacy.io/usage/training
- scispaCy: https://allenai.github.io/scispacy/
