"""Build the shared OR gazetteer (owner: spacy-expert / Tessa).

Single source of truth for surgical item, manufacturer and issue vocabulary.
Writes:

* ``data/patterns/or_patterns.jsonl``      spaCy EntityRuler token patterns
                                           (INSTRUMENT/SUPPLY/EQUIPMENT/MANUFACTURER)
* ``data/patterns/or_issue_patterns.json`` issue Matcher patterns (LEMMA or LOWER)
* ``data/patterns/or_gazetteer.json``      ``{"normalized phrase": [LABEL, id]}``
                                           for NLTK ``MWETokenizer`` in the build and
                                           in the Pyodide live analyzer
  (``build_site_data.py`` copies the gazetteer to ``site/data/``)

Manufacturer names here are FICTIONAL (synthetic data only). Real names may
only enter through real FDA records (skill `data-ethics-privacy`).

Run: ``python pipeline/build_patterns.py``
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS_DIR = ROOT / "data" / "patterns"
sys.path.insert(0, str(ROOT / "pipeline"))

from textnorm import normalize  # noqa: E402

# ---------------------------------------------------------------------------
# Items: id, label, display name, surface variants (lowercase; plurals listed
# explicitly because en_core_web_sm lemmatizes "scissors" -> "scissor").
# ---------------------------------------------------------------------------
ITEMS: list[dict] = [
    # INSTRUMENT ------------------------------------------------------------
    {"id": "metzenbaum_scissors", "label": "INSTRUMENT", "name": "Metzenbaum scissors",
     "variants": ["metzenbaum scissors", "metzenbaum scissor", "metzenbaums", "metzenbaum", "metz scissors", "metz"]},
    {"id": "mayo_scissors", "label": "INSTRUMENT", "name": "Mayo scissors",
     "variants": ["mayo scissors", "mayo scissor", "mayos"]},
    {"id": "kelly_clamp", "label": "INSTRUMENT", "name": "Kelly clamp",
     "variants": ["kelly clamp", "kelly clamps", "kelley clamp", "kelly hemostat", "kelly hemostats", "kellys"]},
    {"id": "hemostat", "label": "INSTRUMENT", "name": "Hemostat",
     "variants": ["hemostat", "hemostats", "mosquito clamp", "mosquito clamps"]},
    {"id": "allis_clamp", "label": "INSTRUMENT", "name": "Allis clamp",
     "variants": ["allis clamp", "allis clamps", "allis"]},
    {"id": "babcock_clamp", "label": "INSTRUMENT", "name": "Babcock clamp",
     "variants": ["babcock clamp", "babcock clamps", "babcock", "babcocks"]},
    {"id": "debakey_forceps", "label": "INSTRUMENT", "name": "DeBakey forceps",
     "variants": ["debakey forceps", "debakeys", "debakey"]},
    {"id": "adson_forceps", "label": "INSTRUMENT", "name": "Adson forceps",
     "variants": ["adson forceps", "adsons", "adson pickups", "adson"]},
    {"id": "needle_driver", "label": "INSTRUMENT", "name": "Needle driver",
     "variants": ["needle driver", "needle drivers", "needle holder", "needle holders"]},
    {"id": "scalpel", "label": "INSTRUMENT", "name": "Scalpel / blade",
     "variants": ["scalpel", "scalpels", "#10 blade", "#10 blades", "#15 blade", "#15 blades", "knife blade", "knife blades"]},
    {"id": "richardson_retractor", "label": "INSTRUMENT", "name": "Richardson retractor",
     "variants": ["richardson retractor", "richardson retractors", "richardsons", "rich retractor"]},
    {"id": "deaver_retractor", "label": "INSTRUMENT", "name": "Deaver retractor",
     "variants": ["deaver retractor", "deaver retractors", "deavers", "deaver"]},
    {"id": "weitlaner_retractor", "label": "INSTRUMENT", "name": "Weitlaner retractor",
     "variants": ["weitlaner retractor", "weitlaner retractors", "weitlaner", "weitlaners"]},
    {"id": "balfour_retractor", "label": "INSTRUMENT", "name": "Balfour retractor",
     "variants": ["balfour retractor", "balfour retractors", "balfour"]},
    {"id": "trocar", "label": "INSTRUMENT", "name": "Trocar",
     "variants": ["trocar", "trocars", "5 mm trocar", "12 mm trocar", "port trocar"]},
    {"id": "lap_grasper", "label": "INSTRUMENT", "name": "Laparoscopic grasper",
     "variants": ["laparoscopic grasper", "laparoscopic graspers", "lap grasper", "lap graspers", "grasper", "graspers"]},
    {"id": "stapler", "label": "INSTRUMENT", "name": "Surgical stapler",
     "variants": ["linear stapler", "linear staplers", "circular stapler", "circular staplers", "skin stapler", "skin staplers", "stapler", "staplers"]},
    {"id": "esu_pencil", "label": "INSTRUMENT", "name": "Bovie / ESU pencil",
     "variants": ["bovie pencil", "bovie pencils", "bovie tip", "bovie", "cautery pencil", "cautery pencils", "electrosurgical pencil", "electrosurgical pencils", "esu pencil"]},
    {"id": "yankauer", "label": "INSTRUMENT", "name": "Yankauer suction",
     "variants": ["yankauer", "yankauers", "yankauer suction", "suction tip", "suction tips"]},
    {"id": "arthroscopic_shaver", "label": "INSTRUMENT", "name": "Arthroscopic shaver",
     "variants": ["arthroscopic shaver", "arthroscopic shavers", "shaver handpiece", "shaver handpieces",
                  "shaver blade", "shaver blades", "shaver", "shavers"]},
    {"id": "clip_applier", "label": "INSTRUMENT", "name": "Clip applier",
     "variants": ["clip applier", "clip appliers", "clip applicator"]},
    # SUPPLY ----------------------------------------------------------------
    {"id": "suction_tubing", "label": "SUPPLY", "name": "Suction tubing",
     "variants": ["suction tubing", "suction tube", "suction tubes"]},
    {"id": "suture", "label": "SUPPLY", "name": "Suture",
     "variants": ["suture", "sutures", "3-0 suture", "2-0 suture", "4-0 suture", "suture packs", "suture pack"]},
    {"id": "staple_cartridge", "label": "SUPPLY", "name": "Staple cartridge / reload",
     "variants": ["staple cartridge", "staple cartridges", "staple reload", "staple reloads", "reloads", "reload"]},
    {"id": "lap_sponge", "label": "SUPPLY", "name": "Lap sponge",
     "variants": ["lap sponge", "lap sponges", "lap pad", "lap pads", "laparotomy sponges", "raytec", "raytecs", "raytec sponges"]},
    {"id": "drape", "label": "SUPPLY", "name": "Drape",
     "variants": ["drape", "drapes", "surgical drape", "surgical drapes", "c-arm drape", "c-arm drapes", "laparotomy drape"]},
    {"id": "gown", "label": "SUPPLY", "name": "Surgical gown",
     "variants": ["gown", "gowns", "surgical gown", "surgical gowns", "sterile gown", "sterile gowns"]},
    {"id": "gloves", "label": "SUPPLY", "name": "Surgical gloves",
     "variants": ["gloves", "glove", "sterile gloves", "surgical gloves"]},
    {"id": "foley", "label": "SUPPLY", "name": "Foley catheter",
     "variants": ["foley", "foleys", "foley catheter", "foley catheters", "foley kit", "foley kits"]},
    {"id": "grounding_pad", "label": "SUPPLY", "name": "Grounding pad",
     "variants": ["grounding pad", "grounding pads", "dispersive pad", "dispersive pads", "bovie pad", "bovie pads"]},
    {"id": "mesh", "label": "SUPPLY", "name": "Surgical mesh",
     "variants": ["mesh", "hernia mesh", "surgical mesh"]},
    {"id": "specimen_bag", "label": "SUPPLY", "name": "Specimen bag",
     "variants": ["specimen bag", "specimen bags", "specimen retrieval bag", "endo bag", "endo bags"]},
    {"id": "bone_wax", "label": "SUPPLY", "name": "Bone wax",
     "variants": ["bone wax"]},
    {"id": "hemostatic_agent", "label": "SUPPLY", "name": "Hemostatic agent",
     "variants": ["hemostatic agent", "hemostatic agents", "hemostatic powder", "hemostatic matrix"]},
    {"id": "sharps_container", "label": "SUPPLY", "name": "Sharps container",
     "variants": ["sharps container", "sharps containers"]},
    {"id": "skin_prep", "label": "SUPPLY", "name": "Skin prep applicator",
     "variants": ["skin prep", "prep applicator", "prep applicators", "prep sticks"]},
    # EQUIPMENT -------------------------------------------------------------
    {"id": "or_table", "label": "EQUIPMENT", "name": "OR table",
     "variants": ["or table", "or tables", "operating table", "operating tables", "bed controls"]},
    {"id": "c_arm", "label": "EQUIPMENT", "name": "C-arm",
     "variants": ["c-arm", "c-arms", "c arm", "fluoro unit"]},
    {"id": "insufflator", "label": "EQUIPMENT", "name": "Insufflator",
     "variants": ["insufflator", "insufflators", "insufflation unit"]},
    {"id": "esu_generator", "label": "EQUIPMENT", "name": "ESU generator",
     "variants": ["esu generator", "esu generators", "esu", "electrosurgical generator", "electrosurgical generators", "bovie generator", "cautery generator"]},
    {"id": "light_source", "label": "EQUIPMENT", "name": "Light source",
     "variants": ["light source", "light sources", "light cable", "light cables"]},
    {"id": "camera_tower", "label": "EQUIPMENT", "name": "Camera tower",
     "variants": ["camera tower", "camera towers", "scope camera", "laparoscopy tower", "video tower", "camera"]},
    {"id": "monitor", "label": "EQUIPMENT", "name": "Monitor",
     "variants": ["monitor", "monitors", "boom monitor", "boom monitors"]},
    {"id": "surgical_robot", "label": "EQUIPMENT", "name": "Surgical robot",
     "variants": ["surgical robot", "robot", "robotic arm", "robotic arms", "robot arm", "robot arms"]},
    {"id": "tourniquet", "label": "EQUIPMENT", "name": "Tourniquet",
     "variants": ["tourniquet", "tourniquets", "tourniquet cuff", "tourniquet machine"]},
    {"id": "suction_canister", "label": "EQUIPMENT", "name": "Suction canister",
     "variants": ["suction canister", "suction canisters", "suction regulator", "wall suction"]},
    {"id": "warming_blanket", "label": "EQUIPMENT", "name": "Warming blanket",
     "variants": ["warming blanket", "warming blankets", "forced-air warmer", "warming unit"]},
    {"id": "sterilizer", "label": "EQUIPMENT", "name": "Sterilizer / autoclave",
     "variants": ["sterilizer", "sterilizers", "autoclave", "autoclaves"]},
    {"id": "microscope", "label": "EQUIPMENT", "name": "Surgical microscope",
     "variants": ["microscope", "microscopes", "surgical microscope"]},
    {"id": "headlight", "label": "EQUIPMENT", "name": "Headlight",
     "variants": ["headlight", "headlights", "headlamp", "headlamps"]},
    {"id": "instrument_tray", "label": "EQUIPMENT", "name": "Instrument tray / set",
     "variants": ["instrument tray", "instrument trays", "tray", "trays", "instrument set", "instrument sets", "lap set", "major set", "pan"]},
]

# Fictional manufacturers (synthetic data only). Checked to avoid well-known
# device-company names; see docs/BUILD-LOG.md for the caveat.
MANUFACTURERS: list[dict] = [
    {"id": "synthetic_mfr_a", "name": "Synthetic Mfr A", "variants": ["synthetic mfr a"]},
    {"id": "synthetic_mfr_b", "name": "Synthetic Mfr B", "variants": ["synthetic mfr b"]},
    {"id": "synthetic_mfr_c", "name": "Synthetic Mfr C", "variants": ["synthetic mfr c"]},
    {"id": "synthetic_mfr_d", "name": "Synthetic Mfr D", "variants": ["synthetic mfr d"]},
    {"id": "synthetic_mfr_e", "name": "Synthetic Mfr E", "variants": ["synthetic mfr e"]},
    {"id": "synthetic_mfr_f", "name": "Synthetic Mfr F", "variants": ["synthetic mfr f"]},
    {"id": "synthetic_mfr_g", "name": "Synthetic Mfr G", "variants": ["synthetic mfr g"]},
    {"id": "synthetic_mfr_h", "name": "Synthetic Mfr H", "variants": ["synthetic mfr h"]},
]
FICTIONAL_MANUFACTURER_NAMES = [m["name"] for m in MANUFACTURERS]

# Single-word variants that are also common verbs ("pan the camera"): the
# ruler runs after the tagger, so gate them on POS=NOUN. Bare "kelly" is
# deliberately NOT a variant: "Dr. Kelly" / "Nurse Kelly" would become an
# INSTRUMENT (verified with en_core_web_sm 3.8.0).
NOUN_ONLY = {"pan"}

# Issues: canonical id -> surface forms (inflections listed explicitly because
# lemmas follow predicted POS: "jammed" tagged ADJ keeps lemma "jammed").
ISSUES: list[dict] = [
    {"id": "misfire", "name": "Misfire", "lemmas": ["misfire"], "forms": ["misfire", "misfired", "misfires", "misfiring", "did not fire", "didn't fire", "failed to fire", "won't fire", "wouldn't fire"]},
    {"id": "jam", "name": "Jam", "lemmas": ["jam"], "forms": ["jam", "jammed", "jams", "jamming", "stuck"]},
    {"id": "dull", "name": "Dull", "lemmas": ["dull"], "forms": ["dull", "duller", "blunt"]},
    {"id": "tear", "name": "Tear / rip", "lemmas": ["tear", "rip"], "forms": ["tear", "tears", "tore", "torn", "tearing", "ripped", "rips", "ripping"]},
    {"id": "fray", "name": "Fray / break", "lemmas": ["fray", "snap"], "forms": ["fray", "frayed", "fraying", "snapped", "breaks", "broke", "broken"]},
    {"id": "leak", "name": "Leak", "lemmas": ["leak"], "forms": ["leak", "leaks", "leaked", "leaking", "leaky"]},
    {"id": "loose", "name": "Loose / slipping", "lemmas": ["slip"], "forms": ["loose", "slipping", "slipped", "slips", "wobbly", "wobbles"]},
    {"id": "overheat", "name": "Overheating", "lemmas": ["overheat"], "forms": ["overheat", "overheated", "overheating", "overheats", "too hot"]},
    {"id": "malfunction", "name": "Malfunction / error", "lemmas": ["malfunction"], "forms": ["malfunction", "malfunctioned", "malfunctioning", "error code", "error codes", "alarmed", "alarming", "kept alarming", "shut off", "shut down", "died", "froze", "freezes", "flickering", "flickered"]},
    {"id": "clog", "name": "Clog / blockage", "lemmas": ["clog"], "forms": ["clog", "clogs", "clogged", "clogging", "kept clogging", "blocked"]},
    {"id": "wet_pack", "name": "Wet pack", "lemmas": [], "forms": ["wet pack", "wet packs", "wet tray", "wet trays"]},
    {"id": "missing_item", "name": "Missing item", "lemmas": [], "forms": ["missing", "incomplete tray", "incomplete set", "incomplete", "not in the tray", "wasn't in the tray"]},
    {"id": "backorder", "name": "Back order / stock-out", "lemmas": ["backorder"], "forms": ["back ordered", "back-ordered", "backordered", "backorder", "back order", "out of stock", "stock-out", "ran out"]},
    {"id": "expired", "name": "Expired", "lemmas": ["expire"], "forms": ["expired", "past expiration", "outdated"]},
    {"id": "bioburden", "name": "Bioburden / contamination", "lemmas": ["contaminate"], "forms": ["bioburden", "contaminated", "contamination", "debris", "residue", "dirty"]},
    {"id": "delay", "name": "Delay / turnover", "lemmas": ["delay"], "forms": ["delay", "delays", "delayed", "waited", "waiting", "slow turnover", "turnover took"]},
    {"id": "hard_to_use", "name": "Hard to use", "lemmas": [], "forms": ["hard to load", "hard to open", "hard to use", "clunky", "cumbersome", "confusing", "awkward", "flimsy", "cheap"]},
]


def _spacy_tokens(phrase: str) -> list[str]:
    """Tokenize a surface phrase the way spaCy's English tokenizer does.

    Uses ``spacy.blank("en")`` (same tokenizer rules as en_core_web_sm) when
    spaCy is importable; falls back to a regex that mirrors it for our
    vocabulary (hyphens and '#' split off).
    """
    try:
        import spacy  # noqa: WPS433

        if "nlp" not in _spacy_tokens.__dict__:
            _spacy_tokens.__dict__["nlp"] = spacy.blank("en")
        nlp = _spacy_tokens.__dict__["nlp"]
        return [t.text.lower() for t in nlp.make_doc(phrase)]
    except ImportError:  # pragma: no cover - build always has spaCy
        return re.findall(r"#|\d+|[a-z]+|-|\.|'", phrase.lower())


def nltk_key(phrase: str) -> str:
    """Gazetteer key: the phrase as the NLTK live analyzer tokenizes it."""
    sys.path.insert(0, str(ROOT / "site" / "py"))
    import nltk  # noqa: WPS433
    from live_analyzer import base_tokens  # noqa: WPS433

    data_dir = str(ROOT / "site" / "nltk_data")
    if data_dir not in nltk.data.path:
        nltk.data.path.insert(0, data_dir)

    return " ".join(base_tokens(phrase))


def entity_patterns() -> list[dict]:
    """EntityRuler patterns (token patterns on LOWER, one per variant)."""
    pats: list[dict] = []
    for item in ITEMS:
        for v in item["variants"]:
            toks = _spacy_tokens(v)
            if toks[:1] == ["or"]:
                # "OR table": only the uppercase room abbreviation, never the conjunction.
                pattern = [{"ORTH": {"IN": ["OR", "Or"]}}] + [{"LOWER": t} for t in toks[1:]]
            elif v in NOUN_ONLY:
                pattern = [{"LOWER": toks[0], "POS": "NOUN"}]
            else:
                pattern = [{"LOWER": t} for t in toks]
            pats.append({"label": item["label"], "pattern": pattern, "id": item["id"]})
    for m in MANUFACTURERS:
        for v in m["variants"]:
            pats.append({"label": "MANUFACTURER", "pattern": [{"LOWER": t} for t in _spacy_tokens(v)], "id": m["id"]})
    # Longer patterns first so the ruler prefers "metzenbaum scissors" over "metzenbaum".
    pats.sort(key=lambda p: (-len(p["pattern"]), p["id"], json.dumps(p["pattern"])))
    return pats


def issue_patterns() -> list[dict]:
    """Matcher patterns for ISSUE: LEMMA *or* LOWER inflected forms."""
    out: list[dict] = []
    for iss in ISSUES:
        pats = []
        for lemma in iss["lemmas"]:
            pats.append([{"LEMMA": lemma}])
        for f in iss["forms"]:
            pats.append([{"LOWER": t} for t in _spacy_tokens(f)])
        out.append({"id": iss["id"], "name": iss["name"], "patterns": pats})
    return out


def gazetteer() -> dict[str, list[str]]:
    """``{normalized phrase: [LABEL, id]}`` for NLTK MWETokenizer / Pyodide."""
    gaz: dict[str, list[str]] = {}
    for item in ITEMS:
        for v in item["variants"]:
            # "or table" in the vocabulary means the uppercase abbreviation.
            surface = "OR" + v[2:] if v.startswith("or ") else v
            for form in {surface, re.sub(r"\besu\b", "ESU", surface)}:
                gaz.setdefault(nltk_key(form), [item["label"], item["id"]])
    for m in MANUFACTURERS:
        for v in m["variants"]:
            gaz.setdefault(nltk_key(v), ["MANUFACTURER", m["id"]])
    for iss in ISSUES:
        for f in iss["forms"]:
            gaz.setdefault(nltk_key(f), ["ISSUE", iss["id"]])
    return dict(sorted(gaz.items()))


def catalog() -> dict:
    """Display names for ids (used by charts and the live analyzer)."""
    return {
        "items": {i["id"]: {"name": i["name"], "label": i["label"]} for i in ITEMS},
        "manufacturers": {m["id"]: {"name": m["name"], "is_fictional": True} for m in MANUFACTURERS},
        "issues": {i["id"]: {"name": i["name"]} for i in ISSUES},
    }


def main() -> None:
    PATTERNS_DIR.mkdir(parents=True, exist_ok=True)
    pats = entity_patterns()
    with (PATTERNS_DIR / "or_patterns.jsonl").open("w", encoding="utf-8") as fh:
        for p in pats:
            fh.write(json.dumps(p, ensure_ascii=False, sort_keys=True) + "\n")
    (PATTERNS_DIR / "or_issue_patterns.json").write_text(
        json.dumps(issue_patterns(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    gaz = gazetteer()
    (PATTERNS_DIR / "or_gazetteer.json").write_text(
        json.dumps(gaz, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (PATTERNS_DIR / "or_catalog.json").write_text(
        json.dumps(catalog(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"[build_patterns] {len(pats)} entity patterns, {len(ISSUES)} issue types, "
          f"{len(gaz)} gazetteer keys -> {PATTERNS_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
