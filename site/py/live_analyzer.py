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
import re
from collections import Counter

import nltk
from nltk.corpus import stopwords
from nltk.metrics.distance import edit_distance
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import MWETokenizer, sent_tokenize, word_tokenize

from textnorm import clean, normalize

ANALYZER_VERSION = "1.1.0"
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

_WORD_RE = re.compile(r"[a-z][a-z0-9_']*")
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
    vocab = sorted({w for k in gazetteer for w in k.split(" ") if w.replace("_", "").isalpha() and len(w) >= 5})
    _state.update(
        stock=stock,
        tuned=tuned,
        lexicon=dict(lexicon),
        gaz={k.replace(" ", "_"): v for k, v in gazetteer.items()},
        single=single,
        vocab=vocab,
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


def _max_dist(word: str) -> int:
    return 1 if len(word) <= 6 else 2


def correct(toks: list[str]) -> tuple[list[str], dict[str, str]]:
    """Fix likely misspellings of gazetteer words with ``nltk.edit_distance``.

    Only tokens of >= 5 letters that are not stopwords, not VADER/OR-lexicon
    words and not already gazetteer words are considered; a correction needs
    the same first letter and a unique best candidate within distance 1
    (<= 6 letters) or 2 (longer words).
    """
    vocab, stop, lex = _state["vocab"], _stopset(), _state["tuned"].lexicon
    vocab_set = set(vocab)
    out, fixes = [], {}
    for t in toks:
        if len(t) < 5 or not t.isalpha() or t in stop or t in lex or t in vocab_set:
            out.append(t)
            continue
        limit = _max_dist(t)
        best, best_d, tie = None, limit + 1, False
        for w in vocab:
            if w[0] != t[0] or abs(len(w) - len(t)) > limit:
                continue
            d = edit_distance(t, w, transpositions=True)
            if d < best_d:
                best, best_d, tie = w, d, False
            elif d == best_d:
                tie = True
        if best is not None and best_d <= limit and not tie:
            fixes[t] = best
            out.append(best)
        else:
            out.append(t)
    return out, fixes


def tokens(text: str, fixes: dict | None = None) -> list[str]:
    """Lowercased tokens, misspellings corrected, gazetteer MWEs joined by '_'."""
    _need()
    toks, found = correct(base_tokens(text))
    if fixes is not None:
        fixes.update(found)
    return _state["mwe"].tokenize(toks)


def content_tokens(toks: list[str]) -> list[str]:
    """Tokens for FreqDist/collocations: stopwords removed, alphabetic (MWEs kept)."""
    stop = _stopset()
    out = []
    for t in toks:
        if t in stop or len(t) < 2:
            continue
        # words, kept negations ("n't") and joined tokens such as or_room_4 / did_n't_fire
        if t in KEEP or _WORD_RE.fullmatch(t):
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
    """Per-sentence VADER (sentences split on the display text).

    Punctuation-only fragments (e.g. the lone "!" left by "!!!") are merged
    into the previous sentence.
    """
    parts: list[str] = []
    for s in sent_tokenize(clean(text)):
        if parts and not any(ch.isalnum() for ch in s):
            parts[-1] = parts[-1] + s
        else:
            parts.append(s)
    out = []
    for s in parts:
        c = score(s)
        out.append({"text": s, "compound": c, "label": label_of(c)})
    return out


def tag(toks: list[str], fixes: dict | None = None) -> tuple[list[dict], list[dict]]:
    """Gazetteer entity + issue tagging over MWE-merged tokens."""
    _need()
    gaz = _state["gaz"]
    corrected = set((fixes or {}).values())
    ents, issues = [], []
    for t in toks:
        hit = gaz.get(t)
        if hit is None:
            continue
        label, ident = hit
        rec = {"text": t.replace("_", " "), "label": label, "id": ident}
        if any(part in corrected for part in t.split("_")):
            rec["fuzzy"] = True
        (issues if label == "ISSUE" else ents).append(rec)
    return ents, issues


def _vader_words(text: str) -> list[str]:
    """Lowercased words of normalize(text): punctuation stripped, split on whitespace/underscore."""
    words = []
    for w in re.split(r"[\s_]+", normalize(text).lower()):
        w = re.sub(r"^[^\w']+|[^\w']+$", "", w).strip("'")
        if w:
            words.append(w)
    return words


def lexicon_hits(text: str) -> tuple[list[dict], str]:
    """Words whose tuned score differs from stock VADER, plus a short note.

    Works on VADER-style words (not MWE-merged tokens), so ``fire`` inside
    ``did_not_fire`` is reported. ``negated`` marks a hit with a negator in
    the preceding 3 words (VADER's own window).
    """
    lex, stock = _state["lexicon"], _state["stock"].lexicon
    words = _vader_words(text)
    seen, out = set(), []
    for i, w in enumerate(words):
        if w in lex and w not in seen and float(lex[w]) != float(stock.get(w, 0.0)):
            seen.add(w)
            neg = [p for p in words[max(0, i - 3):i] if _state["stock"].constants.negated([p], include_nt=True)]
            rec = {"word": w, "or_score": lex[w], "stock_score": stock.get(w), "negated": bool(neg)}
            if neg:
                rec["negator"] = neg[-1]
            out.append(rec)
    parts = []
    for h in out:
        st = "not in stock" if h["stock_score"] is None else f"{h['stock_score']:+.1f} stock"
        t = f"'{h['word']}' ({h['or_score']:+.1f} in OR lexicon, {st})"
        if h["negated"]:
            t += f" is negated by '{h['negator']}'"
        parts.append(t)
    if parts:
        note = "; ".join(parts) + "."
    elif score(text) != score(text, stock=True):
        note = "Tuned and stock scores differ but no changed lexicon word was found; normalization rewrote the text."
        if normalize(text) != text:
            note += f" Normalized: \"{normalize(text)[:80]}\"."
    else:
        note = ""
    return out, note


def analyze_dict(text: str) -> dict:
    """Full NLTK analysis of one comment as a plain dict."""
    _need()
    fixes: dict[str, str] = {}
    toks = tokens(text, fixes)
    content = content_tokens(toks)
    ents, issues = tag(toks, fixes)
    comp = score(text)
    stock_comp = score(text, stock=True)
    hits, note = lexicon_hits(text)
    lab = label_of(comp)
    if not issues:
        ovi = lab
    elif lab == "neutral":
        ovi = "issue_only"
    else:
        ovi = f"{lab}_with_issue"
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
        "lexicon_hits": hits,
        "lexicon_note": note,
        "issue_alert": bool(issues),
        "overall_vs_issue": ovi,
        "corrections": [{"from": k, "to": v} for k, v in fixes.items()],
    }


def analyze(text: str) -> str:
    """Entry point for the Pyodide worker: returns a JSON string."""
    return json.dumps(analyze_dict(text), ensure_ascii=False)
