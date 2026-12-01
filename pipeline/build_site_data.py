"""Build orchestration: dataset -> NLTK + spaCy -> site/data/*.json.

Owner: orchestrator (Harper) — it owns the JSON contract (skill
`json-contract`, frozen in docs/PLAN.md §Contract). Stage logic lives in the
specialists' modules; this file only wires them together and aggregates.

No network access. Runs on the committed synthetic dataset alone; a committed
MAUDE snapshot (``data/raw/maude_snapshot_*.jsonl``) is merged when present.

Run: ``python pipeline/build_site_data.py``  (target < 5 min on Netlify)
"""
from __future__ import annotations

import datetime as dt
import json
import platform
import shutil
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "pipeline", ROOT / "site" / "py"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import build_patterns  # noqa: E402
import nltk_stage  # noqa: E402
import spacy_stage  # noqa: E402
from ethics import scan_text  # noqa: E402
from textnorm import clean, normalize  # noqa: E402

SITE = ROOT / "site"
OUT = SITE / "data"
SYNTHETIC = ROOT / "data" / "synthetic" / "feedback.jsonl"
RAW_DIR = ROOT / "data" / "raw"
PYODIDE_VERSION = "314.0.8"
CHARTJS_VERSION = "4.6.2"


def log(msg: str) -> None:
    print(f"[build_site_data] {msg}", flush=True)


def _r(x: float) -> float:
    return round(float(x), 3)


def _label(c: float) -> str:
    return "positive" if c >= 0.05 else "negative" if c <= -0.05 else "neutral"


def load_records() -> tuple[list[dict], dict]:
    """Synthetic records + newest committed MAUDE snapshot (if any)."""
    recs = [json.loads(line) for line in SYNTHETIC.read_text(encoding="utf-8").splitlines() if line.strip()]
    for r in recs:
        assert r["is_synthetic"] is True and r["source"] == "synthetic", r["id"]
    snaps = sorted(RAW_DIR.glob("maude_snapshot_*.jsonl"))
    maude_info = {"n": 0, "snapshot": None,
                  "note": "No openFDA MAUDE snapshot is committed, so this build uses synthetic data only. "
                          "pipeline/ingest_maude.py is an optional offline tool (needs an openFDA API key)."}
    if snaps:
        m = [json.loads(line) for line in snaps[-1].read_text(encoding="utf-8").splitlines() if line.strip()]
        for r in m:
            r["is_synthetic"] = False
            r["source"] = "maude"
            r.setdefault("text_norm", normalize(r["text_raw"]))
        recs += m
        maude_info = {"n": len(m), "snapshot": snaps[-1].name,
                      "note": "Real FDA MAUDE malfunction narratives (unverified reports; device fields only)."}
    return recs, maude_info


def write_json(name: str, obj) -> None:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")), encoding="utf-8")


def build_comments(records, nl, sp) -> list[dict]:
    comments = []
    for r in records:
        a, s = nl[r["id"]], sp[r["id"]]
        comments.append({
            "id": r["id"],
            "source": r["source"],
            "is_synthetic": r["is_synthetic"],
            "date": r.get("date"),
            "category": r.get("category") or "unknown",
            "role": r.get("role"),
            "service_line": r.get("service_line"),
            "procedure_type": r.get("procedure_type"),
            "item_id": r.get("item_id"),
            "manufacturer": r.get("manufacturer"),
            "rating": r.get("rating"),
            "text": clean(r["text_raw"]),
            "compound": a["compound"],
            "label": a["label"],
            "stock_compound": a["stock_compound"],
            "sentences": [{"text": x["text"], "compound": x["compound"]} for x in a["sentences"]],
            "keywords": sorted(set(a["content_tokens"])),
            "gazetteer_entities": [[e["label"], e["id"]] for e in a["entities"]],
            "entities": s["entities"],
            "issues": sorted({i["id"] for i in s["issues"]}),
            "issue_spans": s["issues"],
            "aspects": s["aspects"],
            "noun_chunks": s["noun_chunks"],
            "lemmas": s["lemmas"],
        })
    return comments


def aggregate_entities(comments, catalog) -> list[dict]:
    agg: dict[str, dict] = {}
    for c in comments:
        ids_in_comment = set()
        for a in c["aspects"]:
            eid = a["entity_id"]
            if not eid or a["label"] not in spacy_stage.ITEM_LABELS:
                continue
            e = agg.setdefault(eid, {"scores": [], "comments": set(), "issues": Counter(), "makers": Counter(),
                                     "sources": Counter(), "label": a["label"], "methods": Counter()})
            e["scores"].append(a["score"])
            e["methods"][a["method"]] += 1
            ids_in_comment.add(eid)
        for eid in ids_in_comment:
            e = agg[eid]
            e["comments"].add(c["id"])
            e["issues"].update(c["issues"])
            if c["manufacturer"]:
                e["makers"][c["manufacturer"]] += 1
            e["sources"][c["source"]] += 1
    out = []
    for eid, e in agg.items():
        labels = Counter(_label(s) for s in e["scores"])
        info = catalog["items"].get(eid, {"name": eid, "label": e["label"]})
        out.append({
            "id": eid, "label": info["label"], "name": info["name"],
            "mentions": len(e["comments"]), "n_aspects": len(e["scores"]),
            "mean_compound": _r(sum(e["scores"]) / len(e["scores"])),
            "pos": labels["positive"], "neu": labels["neutral"], "neg": labels["negative"],
            "top_issues": [{"id": k, "name": catalog["issues"].get(k, {}).get("name", k), "count": v} for k, v in e["issues"].most_common(5)],
            "top_manufacturers": [{"name": k, "count": v} for k, v in e["makers"].most_common(5)],
            "by_source": dict(e["sources"]),
            "methods": dict(e["methods"]),
            "low_n": len(e["comments"]) < 3,
        })
    out.sort(key=lambda x: (-x["mentions"], x["id"]))
    return out


def aggregate_manufacturers(comments, catalog) -> list[dict]:
    fictional = set(build_patterns.FICTIONAL_MANUFACTURER_NAMES)
    agg: dict[str, dict] = defaultdict(lambda: {"scores": [], "items": Counter(), "issues": Counter(), "sources": Counter()})
    for c in comments:
        name = c["manufacturer"]
        if not name:
            ids = [e["id"] for e in c["entities"] if e["label"] == "MANUFACTURER" and e["id"]]
            name = catalog["manufacturers"].get(ids[0], {}).get("name") if ids else None
        if not name:
            continue
        m = agg[name]
        m["scores"].append(c["compound"])
        m["items"].update({e["id"] for e in c["entities"] if e["label"] in spacy_stage.ITEM_LABELS and e["id"]})
        m["issues"].update(c["issues"])
        m["sources"][c["source"]] += 1
    out = []
    for name, m in agg.items():
        labels = Counter(_label(s) for s in m["scores"])
        n = len(m["scores"])
        out.append({
            "name": name, "is_fictional": name in fictional, "mentions": n,
            "mean_compound": _r(sum(m["scores"]) / n),
            "pos": labels["positive"], "neu": labels["neutral"], "neg": labels["negative"],
            "share_negative": _r(labels["negative"] / n),
            "top_items": [{"id": k, "name": catalog["items"].get(k, {}).get("name", k), "count": v} for k, v in m["items"].most_common(5)],
            "top_issues": [{"id": k, "name": catalog["issues"].get(k, {}).get("name", k), "count": v} for k, v in m["issues"].most_common(5)],
            "by_source": dict(m["sources"]),
        })
    out.sort(key=lambda x: (-x["mentions"], x["name"]))
    return out


def aggregate_issues(comments, catalog) -> list[dict]:
    agg: dict[str, dict] = defaultdict(lambda: {"n": 0, "scores": [], "cats": Counter(), "items": Counter(), "sources": Counter(), "forms": Counter()})
    for c in comments:
        for iid in c["issues"]:
            a = agg[iid]
            a["n"] += 1
            a["scores"].append(c["compound"])
            a["cats"][c["category"]] += 1
            a["sources"][c["source"]] += 1
            a["items"].update({e["id"] for e in c["entities"] if e["label"] in spacy_stage.ITEM_LABELS and e["id"]})
        for sp in c["issue_spans"]:
            agg[sp["id"]]["forms"][sp["text"].lower()] += 1
    out = [{
        "id": k, "name": catalog["issues"].get(k, {}).get("name", k), "count": v["n"],
        "share_of_comments": _r(v["n"] / len(comments)),
        "mean_compound": _r(sum(v["scores"]) / v["n"]),
        "by_category": dict(v["cats"]), "by_source": dict(v["sources"]),
        "top_items": [{"id": i, "name": catalog["items"].get(i, {}).get("name", i), "count": n} for i, n in v["items"].most_common(5)],
        "surface_forms": dict(v["forms"].most_common(8)),
    } for k, v in agg.items() if v["n"]]
    out.sort(key=lambda x: (-x["count"], x["id"]))
    return out


def gazetteer_agreement(comments) -> dict:
    """How well live (NLTK + gazetteer) entity tags agree with build (spaCy) tags."""
    tp = fp = fn = 0
    for c in comments:
        live = Counter(tuple(x) for x in c["gazetteer_entities"] if x[0] in spacy_stage.CUSTOM)
        build = Counter((e["label"], e["id"]) for e in c["entities"] if e["label"] in spacy_stage.CUSTOM)
        tp += sum((live & build).values())
        fp += sum((live - build).values())
        fn += sum((build - live).values())
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"reference": "spaCy EntityRuler (build)", "candidate": "NLTK MWETokenizer + exported gazetteer (live)",
            "precision": _r(p), "recall": _r(r), "f1": _r(2 * p * r / (p + r) if p + r else 0.0),
            "tp": tp, "fp": fp, "fn": fn}


def summary(records, comments, maude_info, timings) -> dict:
    def counts(key):
        return dict(sorted(Counter(c[key] or "n/a" for c in comments).items()))

    import nltk
    import spacy

    sent = Counter(c["label"] for c in comments)
    changed = sum(1 for c in comments if _label(c["stock_compound"]) != c["label"])
    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "n_comments": len(comments),
        "is_synthetic_only": maude_info["n"] == 0,
        "data_sources": {
            "synthetic": {"n": sum(c["is_synthetic"] for c in comments), "file": "data/synthetic/feedback.jsonl",
                          "note": "Seeded synthetic OR staff feedback (random.Random(42)); fictional manufacturers; for demonstration only."},
            "maude": maude_info,
        },
        "counts": {"by_source": counts("source"), "by_category": counts("category"),
                   "by_role": counts("role"), "by_service_line": counts("service_line")},
        "sentiment": {"pos": sent["positive"], "neu": sent["neutral"], "neg": sent["negative"]},
        "mean_compound": _r(sum(c["compound"] for c in comments) / len(comments)),
        "or_lexicon_effect": {"labels_changed_vs_stock_vader": changed,
                              "mean_compound_stock": _r(sum(c["stock_compound"] for c in comments) / len(comments))},
        "versions": {"python": platform.python_version(), "nltk": nltk.__version__, "spacy": spacy.__version__,
                     "model": spacy_stage.MODEL, "pyodide": PYODIDE_VERSION, "chartjs": CHARTJS_VERSION},
        "timings_seconds": {k: _r(v) for k, v in timings.items()},
    }


def main() -> None:
    t0 = time.perf_counter()
    timings: dict[str, float] = {}
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    build_patterns.main()                      # spaCy patterns + gazetteer (Tessa)
    catalog = json.loads((ROOT / "data" / "patterns" / "or_catalog.json").read_text(encoding="utf-8"))
    for src, dst in [(ROOT / "data" / "lexicon" / "or_lexicon.json", OUT / "or_lexicon.json"),
                     (ROOT / "data" / "patterns" / "or_gazetteer.json", OUT / "or_gazetteer.json"),
                     (ROOT / "data" / "patterns" / "or_catalog.json", OUT / "or_catalog.json"),
                     (ROOT / "pipeline" / "textnorm.py", SITE / "py" / "textnorm.py")]:
        shutil.copyfile(src, dst)

    records, maude_info = load_records()
    log(f"loaded {len(records)} records (synthetic={sum(r['is_synthetic'] for r in records)}, maude={maude_info['n']})")

    t = time.perf_counter()
    nltk_stage.setup()
    nl = nltk_stage.analyze_records(records)
    terms = nltk_stage.terms(records, nl)
    colls = nltk_stage.collocations(records, nl)
    timings["nltk_stage"] = time.perf_counter() - t
    log(f"NLTK stage: {len(nl)} comments, {len(terms['overall'])} top terms, {len(colls)} collocations "
        f"({timings['nltk_stage']:.1f}s)")

    t = time.perf_counter()
    sp, stats = spacy_stage.process(records, nl)
    showcase = spacy_stage.render_displacy(records, sp, OUT / "displacy")
    timings["spacy_stage"] = time.perf_counter() - t
    log(f"spaCy stage: labels {stats['label_counts']}, {len(showcase)} displaCy showcases ({timings['spacy_stage']:.1f}s)")

    comments = build_comments(records, nl, sp)
    entities = aggregate_entities(comments, catalog)
    makers = aggregate_manufacturers(comments, catalog)
    issues = aggregate_issues(comments, catalog)
    stats["gazetteer_agreement"] = gazetteer_agreement(comments)
    stats["displacy"] = showcase

    t = time.perf_counter()
    import evaluate  # QA (Vera)
    eval_obj = evaluate.run(records, nl, sp)
    timings["evaluation"] = time.perf_counter() - t

    timings["total"] = time.perf_counter() - t0
    write_json("comments.json", comments)
    write_json("entities.json", entities)
    write_json("manufacturers.json", makers)
    write_json("issues.json", issues)
    write_json("terms.json", terms)
    write_json("collocations.json", colls)
    write_json("linguistics.json", stats)
    write_json("eval.json", eval_obj)
    write_json("summary.json", summary(records, comments, maude_info, timings))

    # Ethics gate: published comment text must pass the PHI / wording scan.
    hits = [(c["id"], h) for c in comments for h in scan_text(c["text"])]
    if hits:
        raise SystemExit(f"ethics scan failed: {hits[:5]}")
    log(f"wrote {len(list(OUT.rglob('*')))} files to {OUT.relative_to(ROOT)} in {timings['total']:.1f}s")


if __name__ == "__main__":
    main()
