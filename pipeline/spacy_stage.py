"""spaCy build stage (owner: spacy-expert / Tessa).

``en_core_web_sm`` + an EntityRuler placed **before** ``ner`` (with
``overwrite_ents``) for INSTRUMENT / SUPPLY / EQUIPMENT / MANUFACTURER, an
issue ``Matcher`` (LEMMA or LOWER forms), noun chunks, lemmas,
dependency-based aspect<->opinion pairs scored with the shared VADER + OR
lexicon, and pre-rendered displaCy HTML.

spaCy only runs here, at build time. The browser never runs spaCy.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "pipeline", ROOT / "site" / "py"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import spacy  # noqa: E402
from spacy import displacy  # noqa: E402
from spacy.matcher import Matcher  # noqa: E402
from spacy.util import filter_spans  # noqa: E402

import live_analyzer as la  # noqa: E402
from textnorm import spacy_text  # noqa: E402

MODEL = "en_core_web_sm"
PATTERNS = ROOT / "data" / "patterns" / "or_patterns.jsonl"
ISSUE_PATTERNS = ROOT / "data" / "patterns" / "or_issue_patterns.json"
CUSTOM = ("INSTRUMENT", "SUPPLY", "EQUIPMENT", "MANUFACTURER")
ITEM_LABELS = ("INSTRUMENT", "SUPPLY", "EQUIPMENT")
LIGHT_VERBS = {"get", "keep", "have", "make", "use", "do", "be", "go", "come", "seem", "take", "need"}
PRONOUNS = {"PRON"}
# Shared with the viz palette (site/charts/palette.js). Colour-blind-safe set.
ENT_COLORS = {
    "INSTRUMENT": "#9ecae9",
    "SUPPLY": "#ffd59b",
    "EQUIPMENT": "#c7b8ea",
    "MANUFACTURER": "#b5e3c4",
    "ISSUE": "#f4b6b6",
}

_cache: dict = {}


def load_nlp():
    """Load en_core_web_sm with the OR EntityRuler before ``ner`` (cached)."""
    if "nlp" not in _cache:
        nlp = spacy.load(MODEL)
        ruler = nlp.add_pipe("entity_ruler", before="ner", config={"overwrite_ents": True})
        ruler.from_disk(PATTERNS)
        matcher = Matcher(nlp.vocab)
        for spec in json.loads(ISSUE_PATTERNS.read_text(encoding="utf-8")):
            matcher.add(spec["id"], spec["patterns"])
        _cache.update(nlp=nlp, matcher=matcher)
    return _cache["nlp"], _cache["matcher"]


def load_stock_nlp():
    """The unmodified model (no ruler), used only to show what the ruler fixes."""
    if "stock" not in _cache:
        _cache["stock"] = spacy.load(MODEL)
    return _cache["stock"]


# ---------------------------------------------------------------------------
# Aspect <-> opinion extraction (skill `aspect-sentiment-parsing`, docs/02 §5)
# ---------------------------------------------------------------------------
def _negated(tok) -> bool:
    return any(c.dep_ == "neg" for c in tok.children)


def aspect_pairs(doc) -> list[tuple]:
    """Raw (aspect_token, opinion_token, negated, method) candidates."""
    pairs = []
    for tok in doc:
        neg = _negated(tok)
        if tok.dep_ == "amod":  # dull scissors
            pairs.append((tok.head, tok, neg, "amod"))
            for c in tok.children:  # cheap and flimsy gowns
                if c.dep_ == "conj" and c.pos_ == "ADJ":
                    pairs.append((tok.head, c, _negated(c), "conj"))
        elif tok.dep_ == "acomp":  # clamp was loose
            subj = [c for c in tok.head.children if c.dep_ in ("nsubj", "nsubjpass")]
            neg = neg or _negated(tok.head)
            pairs += [(s, tok, neg, "acomp") for s in subj]
            for c in tok.children:  # was loose and wobbly
                if c.dep_ == "conj" and c.pos_ == "ADJ":
                    pairs += [(s, c, neg, "conj") for s in subj]
        elif tok.pos_ == "VERB" or (tok.pos_ == "AUX" and tok.dep_ == "ROOT"):
            subj = [c for c in tok.children if c.dep_ in ("nsubj", "nsubjpass")]
            obj = [c for c in tok.children if c.dep_ in ("dobj", "attr")]
            if tok.lemma_ in LIGHT_VERBS:
                # follow xcomp: "kept misfiring" -> opinion = misfiring
                for x in tok.children:
                    if x.dep_ in ("xcomp", "ccomp") and x.pos_ in ("VERB", "ADJ"):
                        # a clause with its own subject ("the monitor was flickering")
                        own = [c for c in x.children if c.dep_ in ("nsubj", "nsubjpass")]
                        own += [c for a in x.children if a.dep_ in ("aux", "auxpass")
                                for c in a.children if c.dep_ in ("nsubj", "nsubjpass")]
                        pairs += [(s, x, neg or _negated(x), "xcomp") for s in (own or subj)]
                continue
            if obj and tok.lemma_ in {"love", "like", "hate", "appreciate", "prefer", "dislike"}:
                pairs += [(o, tok, neg, "verb_obj") for o in obj]
            else:
                pairs += [(s, tok, neg, "verb_subj") for s in subj]
    return pairs


def _opinion_phrase(op) -> str:
    toks = [op] + [c for c in op.children if c.dep_ in ("neg", "advmod")]
    # negation on a copula/aux head ("was not loose") lives on the head
    toks += [c for c in op.head.children if c.dep_ == "neg" and op.dep_ in ("acomp", "xcomp")]
    toks = sorted(set(toks), key=lambda t: t.i)
    return " ".join(t.text for t in toks)


def extract_aspects(doc, sent_scores: list[float]) -> list[dict]:
    """Filtered, scored aspect<->opinion pairs plus sentence fallbacks."""
    tok2ent = {}
    for ent in doc.ents:
        if ent.label_ in CUSTOM:
            for t in ent:
                tok2ent[t.i] = ent
    out, seen, covered = [], set(), set()
    for aspect, op, neg, method in aspect_pairs(doc):
        if op.pos_ not in ("ADJ", "VERB") or op.i in tok2ent:
            continue
        if aspect.pos_ in PRONOUNS or aspect.pos_ not in ("NOUN", "PROPN"):
            continue
        ent = tok2ent.get(aspect.i)
        if ent is not None and ent.label_ == "MANUFACTURER":
            continue
        phrase = _opinion_phrase(op)
        sc = la.score(phrase)
        if sc == 0.0 and not neg:
            continue  # opinion carries no sentiment (e.g. "came", "pulled")
        if ent is not None:
            aspect_text, eid, label = ent.text, ent.ent_id_ or None, ent.label_
        else:
            chunk = next((c for c in doc.noun_chunks if c.start <= aspect.i < c.end), None)
            aspect_text = chunk.text if chunk is not None else aspect.text
            eid, label = None, None
        key = (aspect_text.lower(), op.i)
        if key in seen:
            continue
        seen.add(key)
        if ent is not None:
            covered.add(ent.start)
        out.append({"entity_id": eid, "label": label, "aspect_text": aspect_text, "opinion": phrase,
                    "negated": bool(neg), "score": sc, "method": method})
    # Fallback: entities with no dependency pair get their sentence's compound.
    sents = list(doc.sents)
    for ent in doc.ents:
        if ent.label_ not in ITEM_LABELS or ent.start in covered:
            continue
        si = next((i for i, s in enumerate(sents) if s.start <= ent.start < s.end), 0)
        sc = sent_scores[si] if si < len(sent_scores) else sent_scores[-1] if sent_scores else 0.0
        out.append({"entity_id": ent.ent_id_ or None, "label": ent.label_, "aspect_text": ent.text,
                    "opinion": None, "negated": False, "score": sc, "method": "sentence_fallback"})
        covered.add(ent.start)
    return out


def process(records: list[dict], nltk_ana: dict[str, dict]) -> tuple[dict[str, dict], dict]:
    """Run spaCy over all records. Returns (per-id results, corpus stats)."""
    nlp, matcher = load_nlp()
    texts = [spacy_text(r["text_raw"]) for r in records]
    out: dict[str, dict] = {}
    label_counts = Counter()
    chunk_roots_unmatched = Counter()
    lemma_forms: dict[str, Counter] = defaultdict(Counter)
    content_lemmas = Counter()
    methods = Counter()
    for r, doc in zip(records, nlp.pipe(texts, batch_size=256)):
        sents = list(doc.sents)
        # sentence scores for fallback come from the shared VADER on spaCy sentences
        sent_scores = [la.score(s.text) for s in sents]
        ents = []
        for ent in doc.ents:
            label_counts[ent.label_] += 1
            ents.append({"start": ent.start_char, "end": ent.end_char, "label": ent.label_,
                         "id": ent.ent_id_ or None, "text": ent.text})
        spans = filter_spans([doc[s:e] for _, s, e in matcher(doc)])
        issue_ids = {}
        for mid, s, e in matcher(doc):
            issue_ids[(s, e)] = nlp.vocab.strings[mid]
        issues = []
        for sp in spans:
            iid = issue_ids.get((sp.start, sp.end))
            if iid:
                issues.append({"id": iid, "text": sp.text, "start": sp.start_char, "end": sp.end_char,
                               "lemma": " ".join(t.lemma_ for t in sp)})
                for t in sp:
                    lemma_forms[iid][t.lower_] += 1
        ent_tokens = {t.i for e in doc.ents if e.label_ in CUSTOM for t in e}
        chunks = []
        for c in doc.noun_chunks:
            chunks.append(c.text)
            if c.root.i not in ent_tokens and c.root.pos_ == "NOUN":
                chunk_roots_unmatched[c.root.lemma_.lower()] += 1
        lemmas = []
        for t in doc:
            if t.pos_ in ("NOUN", "VERB", "ADJ") and not t.is_stop and t.is_alpha:
                content_lemmas[(t.lemma_.lower(), t.pos_)] += 1
                if t.lemma_.lower() != t.lower_:
                    lemmas.append([t.text, t.lemma_, t.pos_])
        aspects = extract_aspects(doc, sent_scores)
        methods.update(a["method"] for a in aspects)
        out[r["id"]] = {
            "text": doc.text,
            "entities": ents,
            "issues": issues,
            "noun_chunks": chunks,
            "lemmas": lemmas[:12],
            "aspects": aspects,
            "n_sents": len(sents),
        }
    stats = {
        "pipeline": nlp.pipe_names,
        "model": f"{MODEL} {nlp.meta.get('version')}",
        "spacy_version": spacy.__version__,
        "label_counts": dict(label_counts.most_common()),
        "aspect_methods": dict(methods.most_common()),
        "noun_chunk_candidates": [{"lemma": k, "count": v} for k, v in chunk_roots_unmatched.most_common(20)],
        "top_lemmas": [{"lemma": k[0], "pos": k[1], "count": v} for k, v in content_lemmas.most_common(30)],
        "issue_lemma_forms": {k: dict(v.most_common(8)) for k, v in sorted(lemma_forms.items())},
    }
    return out, stats


# ---------------------------------------------------------------------------
# displaCy (skill `displacy-rendering`)
# ---------------------------------------------------------------------------
SHOWCASE_RULES = [
    ("Negation: the parser links “not” to the opinion", lambda r, s: any(a["negated"] for a in s["aspects"])),
    ("Contrast: “…but…” gives two aspects with opposite sentiment",
     lambda r, s: " but " in s["text"] and len({a["score"] > 0 for a in s["aspects"] if a["method"] != "sentence_fallback"}) == 2),
    ("Manufacturer + instrument in one sentence",
     lambda r, s: {"MANUFACTURER", "INSTRUMENT"} <= {e["label"] for e in s["entities"]}),
    ("Eponymous instrument (Kelly) that stock NER would call a PERSON",
     lambda r, s: any(e["id"] == "kelly_clamp" for e in s["entities"])),
    ("Equipment problem (verb as opinion)", lambda r, s: any(a["label"] == "EQUIPMENT" and a["method"] == "verb_subj" for a in s["aspects"])),
    ("Supply with an adjective modifier (amod)", lambda r, s: any(a["label"] == "SUPPLY" and a["method"] in ("amod", "acomp") for a in s["aspects"])),
    ("Light verb + xcomp (“kept misfiring”)", lambda r, s: any(a["method"] == "xcomp" for a in s["aspects"])),
    ("Positive feedback", lambda r, s: any(a["score"] >= 0.5 and a["method"] != "sentence_fallback" for a in s["aspects"])),
]


def render_displacy(records: list[dict], sp: dict[str, dict], out_dir: Path) -> list[dict]:
    """Pre-render entity + compact dependency HTML for 8 showcase comments."""
    nlp, matcher = load_nlp()
    stock = load_stock_nlp()
    out_dir.mkdir(parents=True, exist_ok=True)
    chosen: list[dict] = []
    used = set()
    for title, rule in SHOWCASE_RULES:
        rec = next((r for r in records if r["id"] not in used and len(sp[r["id"]]["text"]) <= 160
                    and rule(r, sp[r["id"]])), None)
        if rec is None:
            continue
        used.add(rec["id"])
        doc = nlp(sp[rec["id"]]["text"])
        # add ISSUE spans for display only (not stored as doc.ents in the data)
        spans = list(doc.ents)
        issue_spans = filter_spans([doc[s:e] for _, s, e in matcher(doc)])
        ents_for_display = filter_spans(spans + [spacy.tokens.Span(doc, s.start, s.end, label="ISSUE") for s in issue_spans
                                                if not any(t.ent_type_ in CUSTOM for t in s)])
        disp = doc.copy() if hasattr(doc, "copy") else doc
        disp.ents = ents_for_display
        ent_html = displacy.render(disp, style="ent", page=False,
                                   options={"ents": list(ENT_COLORS) + ["ORG", "PERSON", "CARDINAL", "TIME", "QUANTITY", "DATE"],
                                            "colors": ENT_COLORS})
        first = list(doc.sents)[0].as_doc()
        dep_html = displacy.render(first, style="dep", page=False,
                                   options={"compact": True, "distance": 110, "word_spacing": 30, "bg": "transparent",
                                            "color": "currentColor"})
        (out_dir / f"{rec['id']}.html").write_text(ent_html, encoding="utf-8")
        (out_dir / f"{rec['id']}_dep.html").write_text(dep_html, encoding="utf-8")
        sdoc = stock(sp[rec["id"]]["text"])
        chosen.append({
            "id": rec["id"],
            "title": title,
            "text": sp[rec["id"]]["text"],
            "ent_file": f"displacy/{rec['id']}.html",
            "dep_file": f"displacy/{rec['id']}_dep.html",
            "stock_ner": [{"text": e.text, "label": e.label_} for e in sdoc.ents],
            "ruler_ner": [{"text": e.text, "label": e.label_, "id": e.ent_id_ or None} for e in doc.ents],
            "aspects": sp[rec["id"]]["aspects"],
            "tokens": [{"text": t.text, "lemma": t.lemma_, "pos": t.pos_, "dep": t.dep_, "head": t.head.text} for t in first],
        })
    return chosen
