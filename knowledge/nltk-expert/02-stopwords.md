# NLTK Stopwords (nltk.corpus.stopwords)

Sources:
- https://www.nltk.org/book/ch02.html (section 4.1, Wordlist Corpora)
- https://www.nltk.org/howto/corpus.html
- https://www.nltk.org/howto/collocations.html (stopwords used as a collocation filter)
- https://www.nltk.org/data.html

Retrieved: 2026-12-01

## What it is
- The NLTK book describes it as "a corpus of stopwords, that is, high-frequency words like *the*, *to* and *also* that we
  sometimes want to filter out of a document before further processing. Stopwords usually have
  little lexical content, and their presence in a text fails to distinguish it from other texts."
- It is a downloadable data package (`stopwords`) installed under `nltk_data/corpora/stopwords/`, with one
  plain-text file per language. You access it lazily through `nltk.corpus.stopwords`. Locally this is a
  `LazyCorpusLoader`, so a missing package only raises `LookupError` on first use.

```python
import nltk
nltk.download("stopwords", quiet=True)
from nltk.corpus import stopwords
stopwords.fileids()          # ['arabic', 'azerbaijani', 'bengali', 'danish', 'dutch', 'english', ...]
EN = set(stopwords.words("english"))
```
(The `fileids()` output above is the howto/corpus doctest. `words(lang)` returns a list, so wrap it in `set()`
for O(1) lookups.)

## The English list: size and contents
- **The NLTK book (ch02) prints a 127-word list** (counted from the page). The words that matter here:
  - pronouns and determiners: `i, me, my, we, you, he, she, it, they, this, that, a, an, the ...`
  - auxiliaries: `am, is, are, was, were, be, been, have, has, had, do, does, did ...`
  - prepositions and particles: `up, down, in, out, on, off, over, under, again, further ...`
  - **negations and degree words: `no`, `nor`, `not`, `only`, `too`, `very`, `few`, `more`, `most`**
  - contraction fragments: `s`, `t`, `don`
- The **current** `stopwords` data package is larger than the book's list. It adds contraction forms such as
  `don't`, `didn't`, `wasn't`, `isn't` and `couldn't`, plus fragments like `ll`, `re`, `ve`, `didn`, `wasn`. The exact
  current count (the project doc says about 198) is **unverified** from nltk.org. The data download was blocked in this
  container and nltk.org shows no count. Check it at build time:
  `python -c "from nltk.corpus import stopwords; print(len(stopwords.words('english')))"`.
- In both versions, **negations are stopwords**. Removing stopwords from "stapler did not fire" leaves
  "stapler fire".

## Customizing
The list is plain Python data. You customize it with set arithmetic, and no NLTK API is needed:
```python
from nltk.corpus import stopwords
BASE = set(stopwords.words("english"))
KEEP = {"no", "not", "nor", "never", "too", "very", "off", "out", "down", "again",
        "don't", "didn't", "doesn't", "wasn't", "weren't", "isn't", "won't", "couldn't",
        "n't"}                                   # n't = Treebank contraction token
DOMAIN_STOP = {"case", "patient", "procedure", "surgery", "today", "used"}
STOP = (BASE - KEEP) | DOMAIN_STOP

def content(tokens):
    return [t for t in tokens if t.lower() not in STOP]
```
- The book's pattern for measuring coverage: `content = [w for w in text if w.lower() not in stopwords]`.
  The book reports that on Reuters, the stopword list filters out "over a quarter of the words of the text" (content_fraction 0.736).
- The collocations howto filters with the list directly:
  `finder.apply_word_filter(lambda w: len(w) < 3 or w.lower() in ignored_words)` (see 05).
- You can also load your own word list file: put a one-word-per-line file in a `corpora/stopwords/`
  directory on `nltk.data.path` and call `stopwords.words("myfile")`. This follows from how a wordlist corpus
  reads files by fileid. That exact behavior is **unverified** on nltk.org pages, so it is simpler to keep a
  JSON or TXT file in the repo and build a Python `set`.

## Gotchas
- The list is **all lowercase**. Compare with `t.lower()`, but only after the `OR` (operating room) normalization.
  Otherwise `OR` becomes `or`, which is a stopword.
- Tokenization mismatch: `word_tokenize("didn't")` gives `['did', "n't"]`. The token `n't` is not in the
  list, while `did` is. So the negation survives as `n't`, but only if you keep that token. Decide on purpose.
- Stopword content changes between data package versions (book list vs current list). Pin and vendor
  the `nltk_data` folder so the Netlify build and the Pyodide browser runtime use the same list.
- Never remove stopwords before VADER. Its negation rules (`NEGATE` set, `n't` check) and booster words
  (`very`, `extremely`) need the raw words (see 03).
- `stopwords.words()` with no argument returns words from all languages. Always pass `"english"`.

## Applying this in OR Insight
- Use `STOP = (BASE - KEEP) | DOMAIN_STOP` only for FreqDist and collocation views. Keep the raw text for VADER.
- Keep negations so complaint phrases like "not sterile", "no suction" and "never arrived" show up as bigrams.
- Grow `DOMAIN_STOP` from the top of `FreqDist.most_common(50)`. Words like "case", "patient" and "room" swamp
  instrument and supply terms.
- Store `KEEP` and `DOMAIN_STOP` in a versioned JSON file shared by the build script and the browser code.
- Report the stopword list size and version in the methods section of the final report.
