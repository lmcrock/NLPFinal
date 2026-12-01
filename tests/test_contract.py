"""JSON contract schema tests for every site/data file (skill json-contract, docs/PLAN.md)."""

def test_summary(site_data):
    s = site_data["summary"]
    assert {"generated_at", "n_comments", "counts", "sentiment", "data_sources", "versions", "is_synthetic_only"} <= set(s)
    assert set(s["counts"]) == {"by_source", "by_category", "by_role", "by_service_line"}
    assert set(s["sentiment"]) == {"pos", "neu", "neg"}
    assert sum(s["sentiment"].values()) == s["n_comments"] == len(site_data["comments"])
    assert s["versions"]["pyodide"] == "314.0.8" and s["versions"]["chartjs"] == "4.6.2"
    assert s["is_synthetic_only"] is True and s["data_sources"]["maude"]["snapshot"] is None


def test_comments(site_data):
    keys = {"id", "source", "is_synthetic", "text", "compound", "label", "stock_compound", "sentences",
            "entities", "aspects", "issues", "noun_chunks", "lemmas", "keywords", "category", "role", "service_line"}
    for c in site_data["comments"]:
        assert keys <= set(c)
        assert -1 <= c["compound"] <= 1
        for e in c["entities"]:
            assert c["text"][e["start"]:e["end"]] == e["text"]
        for a in c["aspects"]:
            assert {"entity_id", "label", "aspect_text", "opinion", "negated", "score", "method"} == set(a)


def test_entities_and_manufacturers(site_data):
    for e in site_data["entities"]:
        assert {"id", "label", "name", "mentions", "mean_compound", "pos", "neu", "neg", "top_issues", "top_manufacturers", "by_source"} <= set(e)
        assert e["label"] in {"INSTRUMENT", "SUPPLY", "EQUIPMENT"}
    for m in site_data["manufacturers"]:
        assert {"name", "is_fictional", "mentions", "mean_compound", "top_items", "top_issues", "by_source"} <= set(m)
        assert m["is_fictional"] is True


def test_terms_collocations_issues(site_data):
    t = site_data["terms"]
    assert {"overall", "negative", "by_category", "by_role", "by_manufacturer", "by_source"} <= set(t)
    for c in site_data["collocations"]:
        assert {"ngram", "count", "score", "measure", "source", "n", "category"} <= set(c)
    for i in site_data["issues"]:
        assert {"id", "name", "count", "share_of_comments"} <= set(i)


def test_eval(site_data):
    ev = site_data["eval"]
    assert {"vader_stock", "vader_tuned", "ruler", "kappa", "team_gold", "template_derived"} <= set(ev)
    assert set(ev["ruler"]["per_label"]) == {"INSTRUMENT", "SUPPLY", "EQUIPMENT", "MANUFACTURER"}
    assert 150 <= ev["team_gold"]["n"] <= 200
    # the OR lexicon must not make things worse on either label source
    assert ev["vader_tuned"]["macro_f1"] >= ev["vader_stock"]["macro_f1"]
    assert ev["template_derived"]["vader_tuned"]["macro_f1"] >= ev["template_derived"]["vader_stock"]["macro_f1"]


def test_shared_files_identical_to_sources(site_data):
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert site_data["or_lexicon"] == json.loads((root / "data/lexicon/or_lexicon.json").read_text())
    assert site_data["or_gazetteer"] == json.loads((root / "data/patterns/or_gazetteer.json").read_text())
    assert (root / "site/py/textnorm.py").read_text() == (root / "pipeline/textnorm.py").read_text()
