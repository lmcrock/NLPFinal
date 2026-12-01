"""Gold-set evaluation -> site/data/eval.json (owner: qa-engineer / Vera).

Two clearly separated label sources (skill `evaluation-metrics`):

1. ``team_gold`` – ``data/gold/gold_labels.jsonl``: a stratified sample of
   synthetic comments hand-labeled by the team (sentiment pos/neu/neg and
   INSTRUMENT/SUPPLY/EQUIPMENT/MANUFACTURER spans) from the text alone,
   without looking at the template or the model output. See
   ``data/gold/README.md`` for the protocol and who labeled it.
2. ``template_derived`` – the generator's intended labels (``gold_sentiment``,
   ``gold_issue``) for every synthetic record. These are NOT human labels.

Metrics: accuracy, macro-F1 and confusion matrix for stock VADER vs VADER +
OR lexicon; exact-span P/R/F1 per entity label (+ lenient overlap, labeled);
Cohen's kappa between the team labels and the template labels.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "gold" / "gold_labels.jsonl"
CLASSES = ["positive", "neutral", "negative"]
ENT_LABELS = ["INSTRUMENT", "SUPPLY", "EQUIPMENT", "MANUFACTURER"]


def _r(x: float) -> float:
    return round(float(x), 3)


def _label(c: float) -> str:
    return "positive" if c >= 0.05 else "negative" if c <= -0.05 else "neutral"


def classification_report(gold: list[str], pred: list[str]) -> dict:
    """Accuracy, macro-F1, per-class P/R/F1 and confusion matrix (rows = gold)."""
    n = len(gold)
    acc = sum(g == p for g, p in zip(gold, pred)) / n if n else 0.0
    per, f1s = {}, []
    for c in CLASSES:
        tp = sum(g == c and p == c for g, p in zip(gold, pred))
        fp = sum(g != c and p == c for g, p in zip(gold, pred))
        fn = sum(g == c and p != c for g, p in zip(gold, pred))
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
        per[c] = {"P": _r(pr), "R": _r(rc), "F1": _r(f1), "support": tp + fn}
        f1s.append(f1)
    conf = {g: {p: sum(1 for a, b in zip(gold, pred) if a == g and b == p) for p in CLASSES} for g in CLASSES}
    return {"n": n, "accuracy": _r(acc), "macro_f1": _r(sum(f1s) / len(f1s)), "per_class": per, "confusion": conf}


def cohen_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    if not n:
        return 0.0
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / (n * n)
    return _r((po - pe) / (1 - pe)) if pe < 1 else 1.0


def _gold_spans(text: str, ents: list[list[str]]) -> list[tuple[int, int, str]]:
    spans, cursor = [], 0
    for surface, label in ents:
        i = text.find(surface, cursor)
        if i < 0:
            i = text.find(surface)
        if i < 0:
            i = text.lower().find(surface.lower())
        if i < 0:
            raise ValueError(f"gold span {surface!r} not found in {text!r}")
        spans.append((i, i + len(surface), label))
        cursor = i + len(surface)
    return spans


def entity_scores(gold: dict[str, list], pred: dict[str, list]) -> dict:
    """Exact-span P/R/F1 per label + micro; lenient (overlap, same label) micro."""
    per = {}
    tot = Counter()
    for lab in ENT_LABELS:
        tp = fp = fn = 0
        for cid in gold:
            g = {s for s in gold[cid] if s[2] == lab}
            p = {s for s in pred.get(cid, []) if s[2] == lab}
            tp += len(g & p)
            fp += len(p - g)
            fn += len(g - p)
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        per[lab] = {"P": _r(pr), "R": _r(rc), "F1": _r(2 * pr * rc / (pr + rc) if pr + rc else 0.0),
                    "support": tp + fn, "tp": tp, "fp": fp, "fn": fn}
        tot.update(tp=tp, fp=fp, fn=fn)
    pr = tot["tp"] / (tot["tp"] + tot["fp"]) if tot["tp"] + tot["fp"] else 0.0
    rc = tot["tp"] / (tot["tp"] + tot["fn"]) if tot["tp"] + tot["fn"] else 0.0
    ltp = lfp = lfn = 0
    for cid in gold:
        g, p = gold[cid], pred.get(cid, [])
        ltp += sum(1 for s in p if any(s[2] == t[2] and s[0] < t[1] and t[0] < s[1] for t in g))
        lfp += sum(1 for s in p if not any(s[2] == t[2] and s[0] < t[1] and t[0] < s[1] for t in g))
        lfn += sum(1 for t in g if not any(s[2] == t[2] and s[0] < t[1] and t[0] < s[1] for s in p))
    lp = ltp / (ltp + lfp) if ltp + lfp else 0.0
    lr = ltp / (ltp + lfn) if ltp + lfn else 0.0
    return {
        "per_label": per,
        "micro": {"P": _r(pr), "R": _r(rc), "F1": _r(2 * pr * rc / (pr + rc) if pr + rc else 0.0)},
        "lenient_overlap_micro": {"P": _r(lp), "R": _r(lr), "F1": _r(2 * lp * lr / (lp + lr) if lp + lr else 0.0),
                                  "note": "Lenient: a predicted span counts if it overlaps a gold span with the same label."},
    }


def issue_scores(records: list[dict], sp: dict[str, dict]) -> dict:
    tp = fp = fn = 0
    for r in records:
        g = set(r.get("gold_issue") or [])
        p = {i["id"] for i in sp[r["id"]]["issues"]}
        tp += len(g & p)
        fp += len(p - g)
        fn += len(g - p)
    pr = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    return {"P": _r(pr), "R": _r(rc), "F1": _r(2 * pr * rc / (pr + rc) if pr + rc else 0.0), "tp": tp, "fp": fp, "fn": fn,
            "note": "spaCy issue Matcher vs the generator's intended issue ids (template-derived). FP includes real "
                    "issue words the template did not intend (e.g. 'delay' in an extra sentence)."}


SECOND = ROOT / "data" / "gold" / "second_annotator.jsonl"
LEXICON = ROOT / "data" / "lexicon" / "or_lexicon.json"
# Entries edited after reading gold disagreements (docs/BUILD-LOG.md "Fix loops"). `stopped` is the
# confirmed post-hoc one; the broader set also reverts the other scoring-direction fixes.
POSTHOC_NARROW = ["stopped"]
POSTHOC_BROAD = ["stopped", "work", "lock", "stick", "seat", "lower"]


def second_annotator(gold: list[dict]) -> dict | None:
    """Cohen's kappa between the first labels and the second LLM annotator (NOT human annotators)."""
    if not SECOND.exists():
        return None
    first = {g["id"]: g["sentiment"] for g in gold}
    sec = [json.loads(l) for l in SECOND.read_text(encoding="utf-8").splitlines() if l.strip()]
    sec = [x for x in sec if x["id"] in first]
    a, b = [first[x["id"]] for x in sec], [x["sentiment"] for x in sec]
    return {"n": len(sec), "kappa": cohen_kappa(a, b), "agreement": _r(sum(x == y for x, y in zip(a, b)) / len(sec)) if sec else 0.0,
            "confusion_first_vs_second": {g: {p: sum(1 for x, y in zip(a, b) if x == g and y == p) for p in CLASSES} for g in CLASSES},
            "note": "Agreement between two LLM agents (Harper/Opus first pass; Vera/Sonnet blind second pass on a "
                    "random subset, text only). Not human inter-annotator agreement; same model family, shared biases."}


def leakage_ablation(gold: list[dict], by_id: dict[str, dict]) -> dict:
    """Tuned-VADER metrics with and without lexicon entries edited after seeing gold disagreements."""
    import sys
    sys.path.insert(0, str(ROOT / "site" / "py"))
    sys.path.insert(0, str(ROOT / "pipeline"))
    import live_analyzer as la
    lex = json.loads(LEXICON.read_text(encoding="utf-8"))
    gs = [g["sentiment"] for g in gold]
    gaz = (ROOT / "data" / "patterns" / "or_gazetteer.json").read_text(encoding="utf-8")
    out = {}
    try:
        for name, drop in (("full_lexicon", []), ("without_stopped", POSTHOC_NARROW), ("without_all_posthoc_fixes", POSTHOC_BROAD)):
            la.configure({k: v for k, v in lex.items() if k not in drop}, gaz)
            pred = [_label(la.score(by_id[g["id"]]["text_raw"])) for g in gold]
            r = classification_report(gs, pred)
            out[name] = {"removed": drop, "n": r["n"], "accuracy": r["accuracy"], "macro_f1": r["macro_f1"]}
    finally:
        la.configure(lex, gaz)
    out["note"] = ("Leakage ablation on the team gold set: the lexicon was also tuned by the same agent that wrote the "
                   "templates, so even the full-vs-ablated gap understates optimism; treat tuned numbers as in-sample.")
    return out


def load_gold() -> list[dict]:
    if not GOLD.exists():
        return []
    return [json.loads(line) for line in GOLD.read_text(encoding="utf-8").splitlines() if line.strip()]


def run(records: list[dict], nl: dict[str, dict], sp: dict[str, dict]) -> dict:
    by_id = {r["id"]: r for r in records}
    gold = [g for g in load_gold() if g["id"] in by_id]
    out: dict = {
        "label_thresholds": {"positive": ">= 0.05", "negative": "<= -0.05"},
        "team_gold": None,
    }
    if gold:
        gs = [g["sentiment"] for g in gold]
        stock = [_label(nl[g["id"]]["stock_compound"]) for g in gold]
        tuned = [_label(nl[g["id"]]["compound"]) for g in gold]
        tmpl = [by_id[g["id"]].get("gold_sentiment") for g in gold]
        gold_spans = {}
        pred_spans = {}
        for g in gold:
            text = sp[g["id"]]["text"]
            gold_spans[g["id"]] = _gold_spans(text, g.get("entities", []))
            pred_spans[g["id"]] = [(e["start"], e["end"], e["label"]) for e in sp[g["id"]]["entities"] if e["label"] in ENT_LABELS]
        annotators = sorted({g.get("annotator", "unknown") for g in gold})
        out["team_gold"] = {
            "n": len(gold),
            "file": "data/gold/gold_labels.jsonl",
            "annotators": annotators,
            "label_distribution": dict(Counter(gs)),
            "by_source": dict(Counter(by_id[g["id"]]["source"] for g in gold)),
            "description": "Stratified sample of synthetic comments labeled by the team from the text alone "
                           "(see data/gold/README.md). One annotation pass; a second independent human annotator "
                           "was not available, so kappa below compares the team labels with the template intent.",
        }
        out["vader_stock"] = classification_report(gs, stock)
        out["vader_tuned"] = classification_report(gs, tuned)
        out["ruler"] = entity_scores(gold_spans, pred_spans)
        out["kappa"] = {
            "team_vs_template": cohen_kappa(gs, tmpl),
            "n": len(gold),
            "note": "Cohen's kappa between team sentiment labels and the generator's template_polarity-derived labels "
                    "(mixed -> neutral). This is label-source agreement, not inter-annotator agreement.",
        }
        out["kappa_second_annotator"] = second_annotator(gold)
        out["leakage_ablation"] = leakage_ablation(gold, by_id)
        out["disagreements_team_vs_tuned"] = [
            {"id": g["id"], "text": sp[g["id"]]["text"], "gold": a, "tuned": b, "stock": c}
            for g, a, b, c in zip(gold, gs, tuned, stock) if a != b
        ][:25]
    syn = [r for r in records if r["is_synthetic"] and r.get("gold_sentiment")]
    out["template_derived"] = {
        "n": len(syn),
        "description": "Labels come from the generator templates (intended polarity; mixed -> neutral). "
                       "Not human labels; reported separately from the team gold set.",
        "vader_stock": classification_report([r["gold_sentiment"] for r in syn], [_label(nl[r["id"]]["stock_compound"]) for r in syn]),
        "vader_tuned": classification_report([r["gold_sentiment"] for r in syn], [_label(nl[r["id"]]["compound"]) for r in syn]),
        "issues": issue_scores(syn, sp),
    }
    return out
