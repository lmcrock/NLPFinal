"""NLTK build stage (owner: nltk-expert / Lex).

Per comment: tokens (OR normalization + gazetteer MWEs), stopword-filtered
keywords, VADER (stock and + OR lexicon) per sentence and per comment,
gazetteer entity/issue tags. Corpus level: FreqDist / ConditionalFreqDist
keywords, bigram/trigram collocations (likelihood ratio + PMI, frequency
filtered), and keyword-in-context concordances.

Per-comment analysis is delegated to ``site/py/live_analyzer.py`` so the build
and the Pyodide live analyzer run the *same* code (QA parity test).
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "pipeline", ROOT / "site" / "py"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import nltk  # noqa: E402
from nltk import ConditionalFreqDist, FreqDist  # noqa: E402
from nltk.collocations import BigramCollocationFinder, TrigramCollocationFinder  # noqa: E402
from nltk.metrics import BigramAssocMeasures, TrigramAssocMeasures  # noqa: E402

import live_analyzer as la  # noqa: E402

NLTK_DATA = ROOT / "site" / "nltk_data"
LEXICON = ROOT / "data" / "lexicon" / "or_lexicon.json"
GAZETTEER = ROOT / "data" / "patterns" / "or_gazetteer.json"
TOP_N = 25


def setup() -> None:
    """Point NLTK at the build's data dir and load the shared lexicon + gazetteer."""
    if str(NLTK_DATA) not in nltk.data.path:
        nltk.data.path.insert(0, str(NLTK_DATA))
    la.configure(LEXICON.read_text(encoding="utf-8"), GAZETTEER.read_text(encoding="utf-8"))


def analyze_records(records: list[dict]) -> dict[str, dict]:
    """Run the shared analyzer over every record. Returns ``{id: analysis}``."""
    out = {}
    for r in records:
        a = la.analyze_dict(r["text_raw"])
        out[r["id"]] = a
    return out


def _fd_list(fd: FreqDist, n: int = TOP_N) -> list[dict]:
    return [{"term": t, "count": c} for t, c in fd.most_common(n)]


def _cfd_dict(cfd: ConditionalFreqDist, n: int = 12) -> dict[str, list[dict]]:
    return {str(cond): _fd_list(cfd[cond], n) for cond in sorted(cfd.conditions(), key=str)}


def terms(records: list[dict], ana: dict[str, dict]) -> dict:
    """FreqDist / ConditionalFreqDist keyword views (terms.json)."""
    fd_all, fd_neg, fd_pos = FreqDist(), FreqDist(), FreqDist()
    pairs = {k: [] for k in ("category", "role", "service_line", "manufacturer", "source")}
    for r in records:
        a = ana[r["id"]]
        toks = a["content_tokens"]
        fd_all.update(toks)
        if a["label"] == "negative":
            fd_neg.update(toks)
        elif a["label"] == "positive":
            fd_pos.update(toks)
        for key in pairs:
            val = r.get(key)
            if val:
                pairs[key] += [(val, t) for t in toks]
    neg_text = [la.tokens(r["text_raw"]) for r in records if ana[r["id"]]["label"] == "negative"]
    text = nltk.Text([t for doc in neg_text for t in doc + ["¶"]])
    conc = {}
    for t, _ in fd_neg.most_common(40):
        if "_" in t or t in la.KEEP:
            continue
        lines = text.concordance_list(t, width=90, lines=5)
        conc[t] = [ln.line.replace(" ¶ ", " | ").replace("¶", "").strip() for ln in lines]
        if len(conc) >= 8:
            break
    return {
        "method": "NLTK FreqDist / ConditionalFreqDist over stopword-filtered tokens (negations kept; gazetteer MWEs joined with _)",
        "n_comments": len(records),
        "n_tokens": fd_all.N(),
        "vocabulary": fd_all.B(),
        "overall": _fd_list(fd_all),
        "negative": _fd_list(fd_neg),
        "positive": _fd_list(fd_pos),
        "hapax_count": len(fd_all.hapaxes()),
        "by_category": _cfd_dict(ConditionalFreqDist(pairs["category"])),
        "by_role": _cfd_dict(ConditionalFreqDist(pairs["role"])),
        "by_service_line": _cfd_dict(ConditionalFreqDist(pairs["service_line"])),
        "by_manufacturer": _cfd_dict(ConditionalFreqDist(pairs["manufacturer"])),
        "by_source": _cfd_dict(ConditionalFreqDist(pairs["source"])),
        "concordance": conc,
    }


def _drop_word(w: str) -> bool:
    return w in la._stopset() or not w.replace("_", "").isalpha()


def collocations(records: list[dict], ana: dict[str, dict]) -> list[dict]:
    """Recurring phrases in NEGATIVE comments: bigrams/trigrams, LR + PMI.

    Uses ``from_documents`` so n-grams never cross comment boundaries, and
    ``apply_freq_filter(3)`` so PMI cannot promote rare pairs.
    """
    out: list[dict] = []
    groups: dict[tuple[str, str], list[list[str]]] = {}
    for r in records:
        if ana[r["id"]]["label"] != "negative":
            continue
        toks = ana[r["id"]]["tokens"]
        for src in ("all", r["source"]):
            for cat in ("all", r.get("category") or "unknown"):
                groups.setdefault((src, cat), []).append(toks)
    for (src, cat), docs in sorted(groups.items()):
        if src != "all" and cat != "all":
            continue  # keep the file small: source split OR category split
        bf = BigramCollocationFinder.from_documents(docs)
        bf.apply_freq_filter(3)
        bf.apply_word_filter(_drop_word)
        tf = TrigramCollocationFinder.from_documents(docs)
        tf.apply_freq_filter(3)
        tf.apply_word_filter(_drop_word)
        specs = [
            (bf, BigramAssocMeasures.likelihood_ratio, "likelihood_ratio", 2, 20 if cat == "all" else 10),
            (bf, BigramAssocMeasures.pmi, "pmi", 2, 15 if cat == "all" else 0),
            (tf, TrigramAssocMeasures.likelihood_ratio, "likelihood_ratio", 3, 15 if cat == "all" else 8),
        ]
        for finder, measure, name, n, k in specs:
            if not k:
                continue
            for ngram, sc in finder.score_ngrams(measure)[:k]:
                out.append({
                    "ngram": list(ngram),
                    "count": int(finder.ngram_fd[ngram]),
                    "score": round(float(sc), 3),
                    "measure": name,
                    "n": n,
                    "source": src,
                    "category": cat,
                    "polarity": "negative",
                    "n_docs": len(docs),
                })
    return out
