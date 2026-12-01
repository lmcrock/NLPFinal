"""Live (Pyodide) analyzer == build output on the same inputs (skill pyodide-runtime).

The Pyodide worker runs site/py/live_analyzer.py; here the same module is run in CPython over 20
fixed comments and compared with what the build wrote to comments.json. The browser path itself
is exercised by tests/e2e/smoke.mjs.
"""


def test_live_equals_build(analyzer, site_data):
    comments = site_data["comments"][:: max(1, len(site_data["comments"]) // 20)][:20]
    assert len(comments) == 20
    for c in comments:
        r = analyzer.analyze_dict(c["text"])
        assert r["compound"] == c["compound"], c["id"]
        assert r["label"] == c["label"]
        assert [s["compound"] for s in r["sentences"]] == [s["compound"] for s in c["sentences"]]
        assert sorted(set(r["content_tokens"])) == c["keywords"]


def test_gazetteer_agreement_high(site_data):
    ag = site_data["linguistics"]["gazetteer_agreement"]
    assert ag["f1"] >= 0.95
