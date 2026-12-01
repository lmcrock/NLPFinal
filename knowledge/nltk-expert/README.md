# NLTK Expert Knowledge Base (OR Insight)

Reference notes for the NLTK parts of the OR Insight pipeline: Netlify build-time Python and NLTK 3.9.4 in
Pyodide. Built from official nltk.org documentation. Local checks used NLTK 3.10.4.
Retrieved: 2026-12-01. Project context: `docs/01-nltk.md`.

## Files
- [01-tokenizers.md](01-tokenizers.md): word_tokenize/sent_tokenize, Punkt and punkt_tab, RegexpTokenizer, MWETokenizer, Treebank contraction and punctuation rules.
- [02-stopwords.md](02-stopwords.md): the English stopword list (negations included!), versions, and how to build a custom KEEP/DOMAIN_STOP set.
- [03-vader.md](03-vader.md): SentimentIntensityAnalyzer, polarity_scores output, compound normalization, constants, lexicon updates, Hutto & Gilbert 2014 citation.
- [04-freqdist.md](04-freqdist.md): FreqDist and ConditionalFreqDist methods (N, B, freq, hapaxes, most_common, tabulate, plot).
- [05-collocations.md](05-collocations.md): Bigram/Trigram finders, filters, nbest/score_ngrams, PMI/LLR/chi-sq/t, nltk.util.ngrams.
- [06-data-downloads.md](06-data-downloads.md): nltk.download/CLI, NLTK_DATA and nltk.data.path order, nltk.data.find, offline/CI and Pyodide, why punkt became punkt_tab.

## Read order
1. 06-data-downloads.md: nothing works without the right data packages.
2. 01-tokenizers.md
3. 02-stopwords.md
4. 03-vader.md
5. 04-freqdist.md
6. 05-collocations.md

## Cross-cutting rules
- Run VADER on raw sentences. Use stopword-filtered, MWE-merged, lowercased tokens only for FreqDist and collocations.
- Keep negations (`not`, `no`, `n't`, ...) out of the stopword list.
- Use `punkt_tab`, not `punkt`, on NLTK >= 3.9. Vendor `nltk_data` and check it with `nltk.data.find` at build time.

## Unverified items
- The current English stopword count (the book shows a 127-word list, and the current package is larger, about 198 per the project doc).
- Positive/negative compound thresholds of +/-0.05 (upstream vaderSentiment convention, not stated on nltk.org).
- Release notes for 3.9.3/3.9.4: the news page's latest entry was 3.9.2 (Oct 2025).
- Loading a custom stopword file via `stopwords.words("<fileid>")`.

## Source URLs
- https://www.nltk.org/api/nltk.tokenize.html
- https://www.nltk.org/api/nltk.tokenize.punkt.html
- https://www.nltk.org/api/nltk.tokenize.regexp.html
- https://www.nltk.org/api/nltk.tokenize.mwe.html
- https://www.nltk.org/api/nltk.tokenize.treebank.html
- https://www.nltk.org/api/nltk.sentiment.vader.html
- https://www.nltk.org/howto/sentiment.html
- https://www.nltk.org/howto/corpus.html
- https://www.nltk.org/book/ch02.html
- https://www.nltk.org/api/nltk.probability.html
- https://www.nltk.org/howto/collocations.html
- https://www.nltk.org/api/nltk.collocations.html
- https://www.nltk.org/api/nltk.metrics.association.html
- https://www.nltk.org/api/nltk.util.html (fetch timed out; used the local docstring)
- https://www.nltk.org/data.html
- https://www.nltk.org/api/nltk.downloader.html
- https://www.nltk.org/api/nltk.data.html
- https://www.nltk.org/news.html
