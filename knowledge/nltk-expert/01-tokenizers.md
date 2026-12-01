# NLTK Tokenizers: word_tokenize, sent_tokenize, Punkt, Regexp, MWE, Treebank

Sources:
- https://www.nltk.org/api/nltk.tokenize.html
- https://www.nltk.org/api/nltk.tokenize.punkt.html
- https://www.nltk.org/api/nltk.tokenize.regexp.html
- https://www.nltk.org/api/nltk.tokenize.mwe.html
- https://www.nltk.org/api/nltk.tokenize.treebank.html
- https://www.nltk.org/news.html

Retrieved: 2026-12-01

Version note: the pages above are the current nltk.org docs. Local checks were run on NLTK 3.10.4;
the browser build uses NLTK 3.9.4 (Pyodide). The signatures below match in both, except where noted.

## word_tokenize / sent_tokenize

```
nltk.tokenize.sent_tokenize(text, language='english')
nltk.tokenize.word_tokenize(text, language='english', preserve_line=False)
```

- `sent_tokenize`: "Return a sentence-tokenized copy of *text*, using NLTK's recommended sentence
  tokenizer (currently `PunktSentenceTokenizer` for the specified language)." `language` is
  "the model name in the Punkt corpus".
- `word_tokenize`: "using NLTK's recommended word tokenizer (currently an improved
  `TreebankWordTokenizer` along with `PunktSentenceTokenizer` for the specified language)."
  `preserve_line`: "A flag to decide whether to sentence tokenize the text or not."
- The docs say `word_tokenize` "requires the Punkt sentence tokenization models to be installed".
  In the local source, `word_tokenize` runs `sent_tokenize` first unless `preserve_line=True`. Then it
  applies the Treebank-style tokenizer to each sentence.
- In the local source, `sent_tokenize` builds a `PunktTokenizer(language)` and caches it with
  `functools.lru_cache`. That tokenizer loads `tokenizers/punkt_tab/<language>/` through `nltk.data.find`.
  Without the **`punkt_tab`** package, it raises `LookupError` (see 06-data-downloads.md).

Official doctest (nltk.tokenize page):
```python
>>> s = '''Good muffins cost $3.88\nin New York.  Please buy me
... two of them.\n\nThanks.'''
>>> word_tokenize(s)
['Good', 'muffins', 'cost', '$', '3.88', 'in', 'New', 'York', '.',
 'Please', 'buy', 'me', 'two', 'of', 'them', '.', 'Thanks', '.']
>>> wordpunct_tokenize(s)   # regex-based, no model needed
['Good', 'muffins', 'cost', '$', '3', '.', '88', 'in', 'New', 'York', '.', ...]
>>> sent_tokenize(s)
['Good muffins cost $3.88\nin New York.', 'Please buy me\ntwo of them.', 'Thanks.']
```

## Punkt (nltk.tokenize.punkt)

- What the docs say it does: "divides a text into a list of sentences by using an unsupervised algorithm to build a
  model for abbreviation words, collocations, and words that start sentences. It must be trained on
  a large collection of plaintext in the target language before it can be used." The algorithm is from Kiss &
  Strunk (2006), *Computational Linguistics* 32: 485-525.
- `PunktSentenceTokenizer(train_text=None, verbose=False, lang_vars=None, token_cls=PunktToken)`.
  "train_text can either be the sole training text for this sentence boundary detector, or can be a
  PunktParameters object."
- `PunktSentenceTokenizer.PUNCTUATION = (';', ':', ',', '.', '!', '?')`
- `PunktTokenizer(lang='english')` (subclass): "Punkt Sentence Tokenizer that loads/saves its
  parameters from/to data files". It has `load_lang(lang='english')` and `save_params()`. This is the 3.9+
  class that reads `punkt_tab` instead of a pickle.
- Domain adaptation, quoted from the docs: "Punkt is designed to learn parameters (a list of abbreviations, etc.)
  unsupervised from a corpus similar to the target domain. The pre-packaged models may therefore be
  unsuitable: use PunktSentenceTokenizer(text) to learn parameters from the given text."
  `PunktTrainer` supports incremental training.
- Output keeps the original whitespace and newlines. "Punctuation following sentences is also included by
  default (from NLTK 3.0 onwards). It can be excluded with the realign_boundaries flag."

```python
from nltk.tokenize.punkt import PunktTokenizer
sent_detector = PunktTokenizer()          # needs punkt_tab/english
sent_detector.tokenize("Dr. Lee opened the tray. It was incomplete.")
```

## RegexpTokenizer (nltk.tokenize.regexp)

```
RegexpTokenizer(pattern, gaps=False, discard_empty=True,
                flags=re.UNICODE | re.MULTILINE | re.DOTALL)
```
- `pattern`: "must not contain capturing parentheses; Use non-capturing parentheses, e.g. (?:…), instead".
- `gaps=True` means the pattern matches the *separators*. `gaps=False` (the default) means it matches the tokens.
- `discard_empty`: drop `''` tokens. These "can only be generated if _gaps == True_".
- Doc example: `RegexpTokenizer(r'\w+|\$[\d\.]+|\S+')`.
- `WhitespaceTokenizer`, `WordPunctTokenizer`, `BlanklineTokenizer`, `regexp_tokenize()` and
  `wordpunct_tokenize()` are in the same module. None of them needs downloaded data.

## MWETokenizer (nltk.tokenize.mwe)

```
MWETokenizer(mwes=None, separator='_');  .add_mwe(mwe);  .tokenize(text: list[str]) -> list[str]
```
- "takes a string which has already been divided into tokens and retokenizes it, merging
  multi-word expressions into single tokens". The input must be a **list of tokens**, not a string.
- The MWEs are stored in a trie (`util.Trie`). With overlapping entries, the longer match wins in the docs' example:
```python
>>> tokenizer = MWETokenizer([('a', 'little'), ('a', 'little', 'bit'), ('a', 'lot')])
>>> tokenizer.add_mwe(('in', 'spite', 'of'))
>>> tokenizer.tokenize('In a little or a little bit or a lot in spite of'.split())
['In', 'a_little', 'or', 'a_little_bit', 'or', 'a_lot', 'in_spite_of']
```

## TreebankWordTokenizer (nltk.tokenize.treebank)

The docs list these steps:
- "split standard contractions, e.g. `don't` -> `do n't` and `they'll` -> `they 'll`"
- "treat most punctuation characters as separate tokens"
- "split off commas and single quotes, when followed by whitespace"
- "separate periods that appear at the end of line"

`tokenize(text, convert_parentheses=False, return_str=False)`. With `convert_parentheses=True`,
`(` becomes `-LRB-` and `)` becomes `-RRB-`. `span_tokenize(text)` yields `(start, end)` offsets.
Doc examples:
```python
>>> TreebankWordTokenizer().tokenize("hi, my name can't hello,")
['hi', ',', 'my', 'name', 'ca', "n't", 'hello', ',']
>>> TreebankWordTokenizer().tokenize("They'll save and invest more.")
['They', "'ll", 'save', 'and', 'invest', 'more', '.']
```
Used on its own, it leaves `'York.'` and `'them.'` attached in the middle of the text, because only line-final periods are split.
`word_tokenize` sentence-splits first to avoid this. (`word_tokenize` uses `NLTKWordTokenizer`, the "improved" Treebank tokenizer in
`nltk.tokenize.destructive`.)

Local check (3.10.4, `preserve_line=True`, so no Punkt):
```
"The stapler didn't fire. Can't find the 3-0 Vicryl; OR 4 delayed (again)!!"
-> ['The','stapler','did',"n't",'fire.','Ca',"n't",'find','the','3-0','Vicryl',';','OR','4',
    'delayed','(','again',')','!','!']
```

## Gotchas
- **`punkt` vs `punkt_tab`**: on 3.9+, `sent_tokenize` and `word_tokenize` need the `punkt_tab` package.
  Downloading only the old `punkt` still raises `LookupError`. NLTK 3.9 release note: "Avoid need for
  pickled models, resolves security vulnerability CVE-2024-39705".
- Contractions become two tokens: `didn't` -> `did` + `n't`, and `can't` -> `ca` + `n't`. The stopword list contains the
  full form `didn't`, so it never matches these pieces. Filter or keep `n't` explicitly.
- `preserve_line=True` skips Punkt, but then only the **final** period is split off (`'fire.'` stays as one token).
- `!!` becomes `'!', '!'`, so emphasis is lost for counting. VADER reads the raw string instead (see 03).
- `MWETokenizer` is case-sensitive and matches tokens exactly. Lowercase before it, and add the MWE tuples in lowercase.
- `wordpunct_tokenize` splits `3.88` into `3 . 88` and `didn't` into `didn ' t`. Avoid it for sizes and doses.
- `RegexpTokenizer` patterns with capturing groups `( )` give wrong output. Use `(?: )`.

## Applying this in OR Insight
- Pipeline order: normalize (`OR 4` -> `or_room_4`, strip `(b)(4)`), then `sent_tokenize`, then `word_tokenize`
  per sentence, then lowercase, then `MWETokenizer` (instrument gazetteer such as `linear_stapler`, `metzenbaum_scissors`).
- For suture and size tokens ("3-0 Vicryl", "#10 blade"), a `RegexpTokenizer` like
  `r"#?\w+(?:[-./']\w+)*|[^\w\s]"` keeps `3-0` and `#10` whole. It needs no data, so it is safe in Pyodide.
- Abbreviations like "pt." and "approx." can break sentences in the wrong place. If this happens often, train
  `PunktSentenceTokenizer(corpus_text)` on the feedback corpus. The docs recommend domain training.
- Score per-sentence VADER on the `sent_tokenize` output, not on Treebank tokens.
- In the browser, ship `tokenizers/punkt_tab/english/` as static files, or fall back to `RegexpTokenizer` if loading fails.
