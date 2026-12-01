"""OR Insight NLTK analyzer (owner: nltk-expert / Lex).

This ONE module is used in two places:

* **Build time** – ``pipeline/nltk_stage.py`` imports it, so every number in
  ``site/data/comments.json`` comes from these functions.
* **Live in the browser** – ``site/worker.js`` loads it into Pyodide (NLTK
  3.9.4) and calls ``analyze(text)``. spaCy does not run in Pyodide, so live
  entity tagging uses the spaCy-exported gazetteer (``or_gazetteer.json``)
  matched with NLTK's ``MWETokenizer``.

No file-system assumptions beyond ``nltk.data.path``; the shared lexicon and
gazetteer are passed in as JSON by ``configure()``.
"""
from __future__ import annotations

import json
from collections import Counter

import nltk
from nltk.corpus import stopwords
from nltk.metrics.distance import edit_distance
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import MWETokenizer, sent_tokenize, word_tokenize

from textnorm import clean, normalize

ANALYZER_VERSION = "1.0.0"
POS_T, NEG_T = 0.05, -0.05

# Stopword policy (skill `nltk-text-processing`): keep negations/intensifiers,
# add OR-domain stopwords tuned from FreqDist output.
KEEP = {
    "not", "no", "nor", "never", "n't", "don't", "didn't", "doesn't", "wasn't", "weren't",
    "won't", "isn't", "aren't", "couldn't", "wouldn't", "shouldn't", "hasn't", "haven't",
    "very", "too", "again", "off", "out", "down",
}
DOMAIN_STOP = {
    "case", "cases", "patient", "procedure", "procedures", "surgery", "room", "today", "used",
    "use", "would", "could", "also", "one", "got", "get", "us", "we", "like", "really",
    "time", "week", "day", "new", "still", "just", "every", "back", "made", "make", "go",
    "went", "even", "way", "came", "come", "need", "needs", "had", "has", "think", "know",
    "'s", "'re", "'ve", "'m", "'ll", "'d", "..", "...", "``", "''", "--",
}

_state: dict = {}


def _stopset() -> set[str]:
    if "stop" not in _state:
        base = set(stopwords.words("english"))
        _state["stop"] = (base - KEEP) | DOMAIN_STOP
    return _state["stop"]


def configure(lexicon, gazetteer, nltk_data_dir: str | None = None) -> None:
    """Load the shared OR lexicon and gazetteer (dicts or JSON strings)."""
    if nltk_data_dir and nltk_data_dir not in nltk.data.path:
        nltk.data.path.insert(0, nltk_data_dir)
    if isinstance(lexicon, str):
        lexicon = json.loads(lexicon)
    if isinstance(gazetteer, str):
        gazetteer = json.loads(gazetteer)
    stock = SentimentIntensityAnalyzer()
    tuned = SentimentIntensityAnalyzer()
    tuned.lexicon.update({k: float(v) for k, v in lexicon.items()})
    multi = [tuple(k.split(" ")) for k in gazetteer if " " in k]
    single = {k: v for k, v in gazetteer.items() if " " not in k}
    _state.update(
        stock=stock,
        tuned=tuned,
        lexicon=dict(lexicon),
        gaz={k.replace(" ", "_"): v for k, v in gazetteer.items()},
        single=single,
        mwe=MWETokenizer(multi, separator="_"),
    )
    _stopset()


def _need():
    if "tuned" not in _state:
        raise RuntimeError("live_analyzer.configure(lexicon, gazetteer) must be called first")


def label_of(compound: float) -> str:
    """VADER thresholds: >= 0.05 positive, <= -0.05 negative, else neutral."""
    if compound >= POS_T:
        return "positive"
    if compound <= NEG_T:
        return "negative"
    return "neutral"


def base_tokens(text: str) -> list[str]:
    """normalize() -> word_tokenize -> lowercase (no MWE merge)."""
    return [t.lower() for t in word_tokenize(normalize(text))]


def tokens(text: str) -> list[str]:
    """Lowercased tokens with gazetteer multi-word expressions joined by '_'."""
    _need()
    return _state["mwe"].tokenize(base_tokens(text))


def content_tokens(toks: list[str]) -> list[str]:
    """Tokens for FreqDist/collocations: stopwords removed, alphabetic (MWEs kept)."""
    stop = _stopset()
    out = []
    for t in toks:
        if t in stop or len(t) < 2:
            continue
        if t.replace("_", "").isalpha():
            out.append(t)
    return out


def score(text: str, stock: bool = False) -> float:
    """VADER compound on the normalized text (raw case kept for CAPS emphasis)."""
    _need()
    sia = _state["stock" if stock else "tuned"]
    return round(sia.polarity_scores(normalize(text))["compound"], 3)


def polarity(text: str) -> dict:
    _need()
    s = _state["tuned"].polarity_scores(normalize(text))
    return {k: round(v, 3) for k, v in s.items()}


def sentences(text: str) -> list[dict]:
    """Per-sentence VADER (sentences split on the display text)."""
    out = []
    for s in sent_tokenize(clean(text)):
        c = score(s)
        out.append({"text": s, "compound": c, "label": label_of(c)})
    return out


def _fuzzy(tok: str):
    """Map a misspelled single token to a gazetteer key (edit distance <= 2)."""
    if len(tok) < 6 or not tok.isalpha():
        return None
    best = None
    for key, val in _state["single"].items():
        if abs(len(key) - len(tok)) > 2 or key[0] != tok[0] or len(key) < 6:
            continue
        d = edit_distance(tok, key)
        if d <= 2 and (best is None or d < best[0]):
            best = (d, key, val)
    return best


def tag(toks: list[str]) -> tuple[list[dict], list[dict]]:
    """Gazetteer entity + issue tagging over MWE-merged tokens."""
    _need()
    gaz, stop, lex = _state["gaz"], _stopset(), _state["tuned"].lexicon
    ents, issues = [], []
    for t in toks:
        hit = gaz.get(t)
        fuzzy = False
        if hit is None and t not in stop and t not in lex:
            f = _fuzzy(t)
            if f:
                hit, fuzzy = f[2], True
        if hit is None:
            continue
        label, ident = hit
        rec = {"text": t.replace("_", " "), "label": label, "id": ident}
        if fuzzy:
            rec["fuzzy"] = True
        (issues if label == "ISSUE" else ents).append(rec)
    return ents, issues


def lexicon_hits(toks: list[str]) -> list[dict]:
    """Words whose score comes from (or was changed by) the OR lexicon."""
    lex, stock = _state["lexicon"], _state["stock"].lexicon
    seen, out = set(), []
    for t in toks:
        if t in lex and t not in seen:
            seen.add(t)
            out.append({"word": t, "or_score": lex[t], "stock_score": stock.get(t)})
    return out


def analyze_dict(text: str) -> dict:
    """Full NLTK analysis of one comment as a plain dict."""
    _need()
    toks = tokens(text)
    content = content_tokens(toks)
    ents, issues = tag(toks)
    comp = score(text)
    stock_comp = score(text, stock=True)
    return {
        "analyzer_version": ANALYZER_VERSION,
        "nltk_version": nltk.__version__,
        "normalized": normalize(text),
        "sentences": sentences(text),
        "compound": comp,
        "label": label_of(comp),
        "scores": polarity(text),
        "stock_compound": stock_comp,
        "stock_label": label_of(stock_comp),
        "n_tokens": len(toks),
        "tokens": toks,
        "content_tokens": content,
        "keywords": [{"term": t, "count": c} for t, c in Counter(content).most_common(12)],
        "entities": ents,
        "issues": issues,
        "lexicon_hits": lexicon_hits(toks),
    }


def analyze(text: str) -> str:
    """Entry point for the Pyodide worker: returns a JSON string."""
    return json.dumps(analyze_dict(text), ensure_ascii=False)
