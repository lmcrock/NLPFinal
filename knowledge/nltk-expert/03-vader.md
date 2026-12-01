# VADER Sentiment in NLTK (nltk.sentiment.vader)

Sources:
- https://www.nltk.org/api/nltk.sentiment.vader.html
- https://www.nltk.org/howto/sentiment.html

Retrieved: 2026-12-01

Citation (verbatim from the NLTK API page): "If you use the VADER sentiment analysis tools, please cite:
Hutto, C.J. & Gilbert, E.E. (2014). VADER: A Parsimonious Rule-based Model for Sentiment Analysis
of Social Media Text. Eighth International Conference on Weblogs and Social Media (ICWSM-14). Ann
Arbor, MI, June 2014."

## API
```
class SentimentIntensityAnalyzer(
    lexicon_file='sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt')
  .polarity_scores(text) -> dict
  .make_lex_dict()       # "Convert lexicon file to a dictionary"
  .lexicon               # dict word -> float (built by make_lex_dict; see source)
  .constants             # VaderConstants instance
```
- It is also importable as `from nltk.sentiment import SentimentIntensityAnalyzer`.
- It needs the **`vader_lexicon`** data package. The constructor calls `nltk.data.load(lexicon_file)`.
- `polarity_scores` docstring: "Return a float for sentiment strength based on the input text. Positive
  values are positive valence, negative value are negative valence." It actually returns a **dict**
  with keys `neg`, `neu`, `pos` and `compound` (see the howto output below).
- Note in the docstring: "Hashtags are not taken into consideration (e.g. #BAD is neutral). If you are interested in
  processing the text in the hashtags too, then we recommend preprocessing your data to remove the #".

Howto example (output verbatim):
```python
>>> from nltk.sentiment.vader import SentimentIntensityAnalyzer
>>> sid = SentimentIntensityAnalyzer()
>>> sid.polarity_scores("The book was good.")
# compound: 0.4404, neg: 0.0, neu: 0.508, pos: 0.492
```
More lines from the howto output:
| Text | compound | neg | neu | pos |
|---|---|---|---|---|
| The book was kind of good. | 0.3832 | 0.0 | 0.657 | 0.343 |
| The plot was good, but the characters are uncompelling and the dialog is not great. | -0.7042 | 0.327 | 0.579 | 0.094 |
| At least it isn't a horrible book. | 0.431 | 0.0 | 0.637 | 0.363 |
| Very bad movie. / VERY bad movie. / VERY BAD movie! | -0.5849 / -0.6732 / -0.7616 | | | |
| "" (empty) | 0.0 | 0.0 | 0.0 | 0.0 |

These examples show what VADER handles: punctuation emphasis, boosters, ALL CAPS, "kind of" dampening,
"but" contrast, negated contractions, emoticons, and slang ("sux").

## How the scores are computed (local 3.10.4 source; same algorithm as the docs describe)
- `compound = normalize(sum_of_valences (+/- punctuation emphasis))`. From the API page:
  `VaderConstants.normalize(score, alpha=15)`: "Normalize the score to be between -1 and 1 using an
  alpha that approximates the max expected value". The source shows `score / sqrt(score*score + alpha)`.
- `pos`, `neg` and `neu` are proportions of the summed positive, negative and neutral word weights. They add up to about 1.0 and
  are rounded to 3 decimals. `compound` is rounded to 4 decimals.
- Lexicon lookups lowercase each word (`item_lowercase in self.lexicon`). The text is split on whitespace,
  and leading and trailing punctuation is stripped. **Tokens of length 1 are dropped.**

## Constants (VaderConstants, verbatim values from the API page)
- `B_INCR = 0.293`, `B_DECR = -0.293` (booster up and down), `C_INCR = 0.733` (ALL-CAPS emphasis),
  `N_SCALAR = -0.74` (negation multiplier).
- `BOOSTER_DICT`: e.g. `absolutely, completely, extremely, really, so, totally, very` = +0.293, and
  `almost, barely, hardly, kinda, less, little, marginally, slightly, somewhat, sorta` = -0.293.
- `NEGATE`: a set including `not, never, none, nor, nothing, nowhere, without, despite, rarely, seldom,
  cannot, didn't/didnt, doesn't, isn't, wasn't, won't, wouldn't, couldn't, shouldn't, aren't, ...`
- `negated(input_words, include_nt=True)`: "Determine if input contains negation words". In the source,
  any word containing `n't` also counts as a negation.
- `SPECIAL_CASE_IDIOMS = {'badass': 1.5, 'cutthemustard': 2, 'handtomouth': -2, 'kissofdeath': -1.5,
  'thebomb': 3, 'theshit': 3, 'yeahright': -2}`
- `PUNC_LIST = ['.', '!', '?', ',', ';', ':', '-', "'", '"', '!!', '!!!', '??', '???', ...]`
- `scalar_inc_dec(word, valence, is_cap_diff)`: "Check if the preceding words increase, decrease, or
  negate/nullify the valence".

## Extending or overriding the lexicon
`lexicon` is a plain dict on the instance, so you can update it in place (this is standard Python; nltk.org has no
separate API for it):
```python
from nltk.sentiment import SentimentIntensityAnalyzer
sia = SentimentIntensityAnalyzer()
sia.lexicon.update({"misfire": -2.5, "misfired": -2.5, "jammed": -2.0,
                    "ergonomic": 2.0, "cut": 0.0, "block": 0.0})
sia.polarity_scores("The linear stapler misfired twice!!")
```
- Keys must be **lowercase** single tokens, because lookup is lowercased and whitespace-split.
- You can also add booster words: `sia.constants.BOOSTER_DICT["super"] = 0.293`. This is an instance attribute
  access to a class dict, so it changes the class for everyone in the process.
- You can also pass a custom `lexicon_file` resource path. The file format is tab-separated `word<TAB>score...`
  (from `make_lex_dict`: the first two tab fields are used).

## Thresholds
- The NLTK docs do **not** define positive/neutral/negative cut-offs. The common convention
  (compound >= 0.05 positive, <= -0.05 negative, otherwise neutral) comes from the upstream vaderSentiment
  project. It is **unverified on nltk.org**. Cite it as a convention and tune it on the labeled set.

## Gotchas
- Pass **raw sentences**, not stopword-filtered or lowercased tokens. Removing `not` or `very`, or lowercasing
  "STUCK", throws away negation, booster and ALL-CAPS signals.
- The lexicon is general-purpose (social media). Clinical words can carry the wrong valence. Audit before you report results.
- Multi-word phrases cannot be added as lexicon keys (whitespace split). Merge them first, e.g. `back_ordered`
  in the text, and add `back_ordered` to the lexicon, or rely on single words.
- `polarity_scores` scores the whole string. For long comments, score each `sent_tokenize` sentence and aggregate.
- Single-character tokens are ignored, so `"x"` or a lone digit has no effect.
- Create one analyzer and reuse it. The howto loop creates one per sentence, which reloads the lexicon each time.

## Applying this in OR Insight
- Score per sentence. Store `{neg, neu, pos, compound}` for each one, plus a comment-level mean and minimum (the minimum shows the worst complaint).
- Keep `data/lexicon/or_lexicon.json` with the domain weights ("misfire", "jammed", "backordered", "dull"),
  and neutralize clinical words ("cut", "block", "trauma", "tumor"). Apply it with `sia.lexicon.update(...)` in both
  the Netlify build and Pyodide.
- Evaluate stock VADER against VADER + OR lexicon on 150-200 hand-labeled comments. Report the threshold you used.
- Use `compound` to rank manufacturers and instruments (mean compound per entity from a ConditionalFreqDist or group-by).
  Show `n` next to each mean.
