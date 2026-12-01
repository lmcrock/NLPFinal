# 01 — What NLTK Does Best in OR Insight

> Scope: the parts of the OR Insight pipeline that **NLTK** should own. spaCy's part is in [02-spacy.md](02-spacy.md).
> Research date: 2026-11-30.

## TL;DR

In OR Insight, NLTK handles **lexical and statistical** work:

| Job | NLTK tool | Why NLTK and not spaCy |
|---|---|---|
| Sentence and word tokenization | `sent_tokenize`, `word_tokenize` (Punkt / `punkt_tab`), `MWETokenizer` | Simple and transparent. Also **runs in the browser** with Pyodide (spaCy does not; see [04](04-netlify-architecture.md)). |
| Stopword removal | `nltk.corpus.stopwords` | Built-in, editable list that is easy to tune for surgical text |
| Sentiment | VADER (`nltk.sentiment.SentimentIntensityAnalyzer`) | No training needed. Works on short, informal, emphatic text such as staff comments. Its lexicon can be extended with OR words. |
| Frequency | `FreqDist`, `ConditionalFreqDist` | One-line counts of top complaints, split by category, role or manufacturer |
| Collocations / n-grams | `BigramCollocationFinder`, `TrigramCollocationFinder`, `BigramAssocMeasures` (PMI, likelihood ratio) | Finds recurring phrases such as "staple misfire", "back ordered" and "tray incomplete" with no labels |
| Keyword in context | `nltk.Text(...).concordance()` | Lets a reviewer see every sentence around "jammed" |
| Fuzzy matching | `nltk.edit_distance` | Catches misspellings such as "metzenbaum" vs "metz" vs "metzenbalm" |

spaCy then adds the **linguistic structure**: entities, noun chunks, lemmas and dependencies.

---

## 1. Tokenization

### Setup (NLTK 3.9.x)

NLTK 3.9 replaced the pickled `punkt` model with **`punkt_tab`** for security reasons. Download it explicitly:

```python
import nltk
for pkg in ["punkt_tab", "stopwords", "vader_lexicon"]:
    nltk.download(pkg, quiet=True)
```

On Netlify, download into a project folder at **build time** (`python -m nltk.downloader -d ./nltk_data punkt_tab stopwords vader_lexicon`) and set `nltk.data.path`. The same files can also be served as static assets for the in-browser Pyodide version (see [04](04-netlify-architecture.md)).

### Surgical-text pitfalls and fixes

| Pitfall | Example | Fix |
|---|---|---|
| **"OR" becomes the stopword "or" after lowercasing** | "OR 4 was delayed" → `or`, `4`, `delayed` | Before lowercasing, normalize `\bOR\b` (uppercase only) → `operating_room`, and `OR\s?(\d+)` → `or_room_\1` |
| Multi-word instruments split apart | "Metzenbaum scissors", "linear stapler", "Bovie pencil" | `nltk.tokenize.MWETokenizer` with the instrument gazetteer exported by spaCy (shared `patterns.jsonl`) |
| Sizes and units | "3-0 Vicryl", "#10 blade", "5 mm trocar" | Regex pre-pass: `RegexpTokenizer` or custom normalization (`3-0` → `size_3_0`) |
| Abbreviations | "pt", "lap chole", "SPD", "C-arm" | A small abbreviation map applied before tokenizing |
| ALL CAPS narratives (FDA MAUDE) | "IT WAS REPORTED THAT THE STAPLER MISFIRED" | Lowercase for NLTK stats. For spaCy NER, case matters (see doc 02). Keep both `text_raw` and `text_norm`. |
| FDA redaction tokens | "(b)(4)", "(b)(6)" | Strip with regex `\(b\)\(\d\)` before analysis |

```python
from nltk.tokenize import word_tokenize, sent_tokenize, MWETokenizer
import re

ABBREV = {"pt": "patient", "spd": "sterile_processing", "lap": "laparoscopic"}

def normalize(text: str) -> str:
    text = re.sub(r"\(b\)\(\d\)", " ", text)                 # FDA redactions
    text = re.sub(r"\bOR\s?(\d+)\b", r"or_room_\1", text)    # "OR 4" -> or_room_4
    text = re.sub(r"\bOR\b", "operating_room", text)        # case-sensitive on purpose
    return text

mwe = MWETokenizer([("metzenbaum", "scissors"), ("linear", "stapler"),
                    ("bovie", "pencil"), ("lap", "pads")], separator="_")

def tokens(text):
    toks = [t.lower() for t in word_tokenize(normalize(text))]
    toks = [ABBREV.get(t, t) for t in toks]
    return mwe.tokenize(toks)
```

## 2. Stopwords: customize, don't just apply

The stock English list (`stopwords.words("english")`; the NLTK book prints 127 words, newer data releases have more, so count it at build time) **removes negations** such as `not`, `no`, `nor`, `don't` and `wasn't`. That wrecks complaint analysis ("stapler did **not** fire").

Recommended policy:

```python
from nltk.corpus import stopwords
BASE = set(stopwords.words("english"))
KEEP = {"not", "no", "nor", "never", "n't", "don't", "didn't", "doesn't", "wasn't",
        "weren't", "won't", "isn't", "aren't", "couldn't", "very", "too", "again", "off", "out", "down"}
DOMAIN_STOP = {"case", "patient", "procedure", "surgery", "room", "today", "used", "use",
               "would", "could", "also", "one"}           # tune from FreqDist output
STOP = (BASE - KEEP) | DOMAIN_STOP
```

- `word_tokenize` splits "didn't" into `did` + `n't`, so the full forms in the list never match tokens. Keep `n't` explicitly (it is in `KEEP` above).
- Use `STOP` for **frequency and collocation** views.
- **Never** remove stopwords before VADER. VADER needs negations, intensifiers ("very", "extremely") and punctuation ("!!!") in the raw text.

## 3. VADER sentiment, tuned for the OR

VADER (Hutto & Gilbert, 2014) is a lexicon- and rule-based scorer. It returns `neg`, `neu`, `pos` and a normalized `compound` score in [-1, 1]. It handles negation, degree words ("very"), ALL CAPS emphasis, "but" contrast and exclamation marks. All of these show up in staff feedback.

**Standard thresholds:** compound ≥ 0.05 → positive, ≤ -0.05 → negative, otherwise neutral.

### Domain lexicon extension (high-value, low-effort)

VADER's general lexicon doesn't know that "misfire", "backordered" or "bioburden" are bad, or that "sharp" is good for scissors. Extend it like this:

```python
from nltk.sentiment import SentimentIntensityAnalyzer
sia = SentimentIntensityAnalyzer()

OR_LEXICON = {
    # negative (VADER scale is roughly -4..+4)
    "misfire": -2.5, "misfired": -2.5, "jammed": -2.0, "jams": -2.0, "jam": -1.8,
    "dull": -1.8, "frayed": -1.8, "tore": -1.8, "ripped": -1.8, "leaking": -2.0, "leaked": -2.0,
    "backordered": -1.5, "backorder": -1.5, "missing": -1.5, "incomplete": -1.5,
    "expired": -1.8, "bioburden": -2.5, "contaminated": -2.8, "wet": -1.0,  # "wet pack" in SPD
    "malfunctioned": -2.5, "overheated": -2.0, "flickering": -1.5, "delay": -1.5, "delayed": -1.5,
    "recalled": -1.5, "flimsy": -1.8, "clunky": -1.5, "cumbersome": -1.5,
    # positive
    "sharp": 1.5, "ergonomic": 2.0, "intuitive": 1.8, "reliable": 2.0, "smooth": 1.5,
    "seamless": 2.0, "streamlined": 1.8, "efficient": 1.8, "durable": 1.8, "secure": 1.2,
}
sia.lexicon.update(OR_LEXICON)
```

**Audit the existing lexicon** for clinical words that VADER scores as emotional but that are neutral in the OR. We checked the VADER lexicon (the `vaderSentiment` package, whose lexicon NLTK also uses) and these are **present and negative**:

| Word | Stock VADER score | OR meaning | Recommendation |
|---|---|---|---|
| `cut` | -1.1 | "cut the suture" | set `0.0` |
| `block` | -1.9 | nerve block (anesthesia) | set `0.0` |
| `trauma` | -1.8 | trauma service line | set `0.0` |
| `tumor` | -1.6 | procedure context | set `0.0` |
| `pain` | -2.3 | usually patient context, rarely about devices | leave, or `0.0` if it skews results |
| `kill` | -3.7 | rare | leave |

Already in the lexicon and sensible: `dull` -1.7, `delay` -1.3, `delayed` -0.9, `missing` -1.2, `stuck` -1.0, `fail` -2.5, `efficient` +1.8. **Not** in the lexicon (so our additions matter): `sharp`, `misfire`, `jammed`, `flimsy`, `reliable`, `smooth`, `wet`, `bleeding`.

Record every change in a versioned file (`data/lexicon/or_lexicon.json`) so the build pipeline and the in-browser version use the same lexicon.

### Sentence-level and aspect-level scoring

Comments often mix sentiment: *"Love the new drapes but the gowns tear at the sleeve."* Score **per sentence** (`sent_tokenize`) and keep the per-sentence scores. spaCy's dependency parse then attaches each opinion to its target (the aspect). See [02 §5](02-spacy.md#5-dependency-parsing--aspect-based-sentiment).

### Evaluation

Hand-label 150–200 comments (positive / neutral / negative) and report accuracy and macro-F1 for:
1. stock VADER
2. VADER plus `OR_LEXICON`

The before/after comparison is a strong, simple result for a final project.

## 4. Frequency distributions

```python
from nltk import FreqDist, ConditionalFreqDist
fd = FreqDist(t for doc in docs for t in tokens(doc.text) if t.isalpha() and t not in STOP)
fd.most_common(25)

# Complaints by category, role, or manufacturer
cfd = ConditionalFreqDist((doc.category, t) for doc in docs for t in tokens(doc.text)
                          if t not in STOP and t.isalpha())
cfd["instrument"].most_common(10)
```

Dashboard uses:
- Top terms overall
- Top terms in **negative** comments only (filter by VADER first)
- Top terms per manufacturer / service line / role

## 5. Collocations and n-grams

Collocations show recurring problem phrases without any labels.

```python
from nltk.collocations import BigramCollocationFinder, TrigramCollocationFinder
from nltk.metrics import BigramAssocMeasures, TrigramAssocMeasures

words = [t for doc in negative_docs for t in tokens(doc.text)]
bf = BigramCollocationFinder.from_words(words, window_size=2)
bf.apply_freq_filter(3)                                 # ignore rare pairs (PMI loves rare pairs)
bf.apply_word_filter(lambda w: w in STOP or not w.isalpha())
bf.nbest(BigramAssocMeasures.likelihood_ratio, 20)      # robust ranking
bf.nbest(BigramAssocMeasures.pmi, 20)                   # "surprising" pairs

tf = TrigramCollocationFinder.from_words(words)
tf.apply_freq_filter(3)
tf.nbest(TrigramAssocMeasures.likelihood_ratio, 15)
```

Notes:
- **PMI** overrates rare pairs, so always apply `apply_freq_filter`. **Log-likelihood ratio** is the safer default.
- Collocations found here are **candidates for new gazetteer patterns** in spaCy's EntityRuler (feedback loop between the two libraries).

## 6. Other NLTK features worth using

- `nltk.Text(tokens).concordance("jammed", width=100)`: keyword-in-context view for reviewers.
- `nltk.edit_distance` / `nltk.metrics.distance.jaro_winkler_similarity`: map misspellings to canonical instrument names before gazetteer lookup.
- `nltk.util.ngrams`: n-gram features if the team adds a simple classifier (for example `NaiveBayesClassifier` on category). Optional.

## 7. What NLTK should NOT do here

- **Named entities**: `nltk.ne_chunk` is outdated and weak on product and company names. Use spaCy.
- **Lemmatization**: `WordNetLemmatizer` needs POS tags passed by hand. spaCy's lemmatizer is POS-aware automatically.
- **Dependency parsing**: NLTK has no modern pretrained dependency parser. Use spaCy.

## Sources

- NLTK documentation (tokenize, sentiment.vader, collocations, probability): https://www.nltk.org/api/nltk.html
- NLTK collocations how-to: https://www.nltk.org/howto/collocations.html
- VADER paper: Hutto, C.J. & Gilbert, E. (2014). *VADER: A Parsimonious Rule-based Model for Sentiment Analysis of Social Media Text.* ICWSM. https://github.com/cjhutto/vaderSentiment
- NLTK release notes (`punkt_tab` replacing pickled `punkt` in 3.8.2+/3.9): https://www.nltk.org/news.html
- NLTK 3.9.4 is prebuilt in Pyodide: https://pyodide.org/en/stable/usage/packages-in-pyodide.html
