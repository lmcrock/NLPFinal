"""spaCy stage: EntityRuler before ner, patterns, lemmas, issue Matcher, aspect pairs (docs/02 §5)."""
import json
from pathlib import Path

import pytest

import spacy_stage

ROOT = Path(__file__).resolve().parents[1]


def ents(doc):
    return {(e.text, e.label_, e.ent_id_) for e in doc.ents}


def test_ruler_before_ner(nlp):
    names = nlp.pipe_names
    assert names.index("entity_ruler") < names.index("ner")


def test_kelly_is_instrument_not_person(nlp):
    assert ("Kelly clamp", "INSTRUMENT", "kelly_clamp") in ents(nlp("Hand me a Kelly clamp."))


def test_scissors_lemma_and_plural_pattern(nlp):
    doc = nlp("The Metzenbaum scissors were dull.")
    assert ("Metzenbaum scissors", "INSTRUMENT", "metzenbaum_scissors") in ents(doc)
    assert [t.lemma_ for t in doc if t.text == "scissors"] == ["scissor"]


@pytest.mark.parametrize("text,span,label,eid", [
    ("The C-arm froze.", "C-arm", "EQUIPMENT", "c_arm"),
    ("Staple reloads were back ordered.", "Staple reloads", "SUPPLY", "staple_cartridge"),
    ("Synthetic Mfr A gowns tore.", "Synthetic Mfr A", "MANUFACTURER", "synthetic_mfr_a"),
    ("The OR table would not lower.", "OR table", "EQUIPMENT", "or_table"),
    ("Bovie pencil overheated.", "Bovie pencil", "INSTRUMENT", "esu_pencil"),
])
def test_patterns_positive(nlp, text, span, label, eid):
    assert (span, label, eid) in ents(nlp(text))


def test_near_miss_negative(nlp):
    # "or" the conjunction must not start an OR-table entity; "table" alone is not equipment
    doc = nlp("Put it on the table or the cart.")
    assert not any(e.label_ in spacy_stage.CUSTOM for e in doc.ents)


@pytest.mark.parametrize("text", ["Dr. Kelly said the clamp was loose.", "We had to pan the camera left."])
def test_name_and_verb_near_miss(nlp, text):
    # a surname is not a Kelly clamp; the verb "pan" is not an instrument pan
    doc = nlp(text)
    assert not any(e.ent_id_ in ("kelly_clamp", "instrument_tray") for e in doc.ents)


def test_noun_pan_and_kellys_positive(nlp):
    assert ("pan", "EQUIPMENT", "instrument_tray") in ents(nlp("The pan was wet."))
    assert ("Kellys", "INSTRUMENT", "kelly_clamp") in ents(nlp("The Kellys were loose."))


def test_issue_matcher_lemma_and_forms(nlp, matcher):
    doc = nlp("The stapler jammed, then kept misfiring and the gown was torn.")
    ids = {nlp.vocab.strings[m] for m, _, _ in matcher(doc)}
    assert {"jam", "misfire", "tear"} <= ids


def pairs(nlp, text):
    doc = nlp(text)
    return {(a["aspect_text"].lower(), a["opinion"].lower() if a["opinion"] else None, a["negated"])
            for a in spacy_stage.extract_aspects(doc, [0.0] * 5) if a["method"] != "sentence_fallback"}


def test_verified_aspect_pairs(analyzer, nlp):
    p = pairs(nlp, "The clamp was loose and the linear stapler misfired.")
    assert ("the clamp", "loose", False) in p and ("linear stapler", "misfired", False) in p
    p = pairs(nlp, "Love the Synthetic Mfr A drapes but the Metzenbaum scissors were dull.")
    assert ("drapes", "love", False) in p and ("metzenbaum scissors", "dull", False) in p
    assert not any(o == "surgical" for _, o, _ in p)  # no opinion inside an entity span
    p = pairs(nlp, "We got cheap and flimsy gowns again.")
    assert ("gowns", "cheap", False) in p and ("gowns", "flimsy", False) in p


def test_negated_pair_scores_negative(analyzer, nlp):
    doc = nlp("The Bovie pencil did not work.")
    a = [x for x in spacy_stage.extract_aspects(doc, [0.0]) if x["method"] != "sentence_fallback"][0]
    assert a["negated"] and a["score"] < 0 and a["entity_id"] == "esu_pencil"


def test_light_verb_follows_xcomp(analyzer, nlp):
    p = pairs(nlp, "The staple cartridges kept misfiring.")
    assert ("staple cartridges", "misfiring", False) in p


def test_gazetteer_export_matches_patterns():
    gaz = json.loads((ROOT / "data/patterns/or_gazetteer.json").read_text())
    assert gaz["linear_stapler".replace("_", " ")] == ["INSTRUMENT", "stapler"]
    assert gaz["operating_room table"] == ["EQUIPMENT", "or_table"]
    assert {v[0] for v in gaz.values()} == {"INSTRUMENT", "SUPPLY", "EQUIPMENT", "MANUFACTURER", "ISSUE"}


def test_displacy_files(site_data):
    show = site_data["linguistics"]["displacy"]
    assert 6 <= len(show) <= 10
    for s in show:
        html = (ROOT / "site/data" / s["ent_file"]).read_text()
        assert "<mark" in html
        assert "<svg" in (ROOT / "site/data" / s["dep_file"]).read_text()


@pytest.mark.parametrize("text,span,label,eid", [
    ("The arthroscopic shaver kept clogging.", "arthroscopic shaver", "INSTRUMENT", "arthroscopic_shaver"),
    ("Suction tubing clogged twice.", "Suction tubing", "SUPPLY", "suction_tubing"),
])
def test_shaver_and_tubing_with_clog(nlp, matcher, text, span, label, eid):
    doc = nlp(text)
    assert (span, label, eid) in ents(doc)
    assert "clog" in {nlp.vocab.strings[m] for m, _, _ in matcher(doc)}


def test_shaved_near_miss(nlp, matcher):
    # the verb "shaved" is neither the shaver instrument nor a clog issue
    doc = nlp("The surgeon shaved the area before draping.")
    assert not any(e.ent_id_ == "arthroscopic_shaver" for e in doc.ents)
    assert "clog" not in {nlp.vocab.strings[m] for m, _, _ in matcher(doc)}


def test_gazetteer_shaver_tubing_clog_keys():
    gaz = json.loads((ROOT / "data/patterns/or_gazetteer.json").read_text())
    assert gaz["arthroscopic shaver"] == ["INSTRUMENT", "arthroscopic_shaver"]
    assert gaz["shavers"] == ["INSTRUMENT", "arthroscopic_shaver"]
    assert gaz["suction tubing"] == ["SUPPLY", "suction_tubing"]
    assert gaz["kept clogging"] == ["ISSUE", "clog"] and gaz["clogged"] == ["ISSUE", "clog"]
    assert "shaved" not in gaz
