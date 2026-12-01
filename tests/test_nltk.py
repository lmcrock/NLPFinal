"""NLTK stage: tokenizing, stopwords, VADER + OR lexicon, FreqDist, collocations."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_nltk_version_matches_pyodide():
    import nltk
    assert nltk.__version__ == "3.9.4"
    assert "nltk==3.9.4" in (ROOT / "requirements.txt").read_text()


def test_or_not_a_stopword_after_normalization(analyzer):
    toks = analyzer.tokens("OR 4 was delayed or cancelled")
    assert "or_room_4" in toks and "or" in toks
    content = analyzer.content_tokens(toks)
    assert "or_room_4" in content and "or" not in content


def test_negations_kept(analyzer):
    content = analyzer.content_tokens(analyzer.tokens("The drapes didn't arrive and were not sterile"))
    assert "n't" in content and "not" in content
    # the issue phrase "didn't fire" is kept whole as a gazetteer MWE
    assert "did_n't_fire" in analyzer.content_tokens(analyzer.tokens("The stapler didn't fire"))


def test_mwe_gazetteer(analyzer):
    toks = analyzer.tokens("The Metzenbaum scissors and linear stapler")
    assert "metzenbaum_scissors" in toks and "linear_stapler" in toks


def test_negation_scores_negative(analyzer):
    assert analyzer.score("The circular stapler did not fire.") < -0.05


def test_or_lexicon_neutralizes_clinical_words(analyzer):
    assert analyzer.score("Cut the suture and place the block.", stock=True) < 0
    assert analyzer.score("Cut the suture and place the block.") == 0.0


def test_domain_words_added(analyzer):
    assert analyzer.score("The stapler misfired.") < -0.3
    assert analyzer.score("The scissors were sharp.") > 0.3


def test_caps_emphasis(analyzer):
    assert analyzer.score("The gowns tore AGAIN!!!") <= analyzer.score("The gowns tore again")


def test_mixed_but_comment_has_two_sentence_polarities(analyzer):
    sents = analyzer.sentences("Love the new drapes. But the gowns tore at the sleeve.")
    assert [s["label"] for s in sents] == ["positive", "negative"]


def test_fuzzy_correction(analyzer):
    r = analyzer.analyze_dict("The metzenbalm scisors were dull and the stappler jamed.")
    ids = {e["id"] for e in r["entities"]}
    assert {"metzenbaum_scissors", "stapler"} <= ids
    assert any(e.get("fuzzy") for e in r["entities"])
    assert {i["id"] for i in r["issues"]} >= {"dull", "jam"}


def test_analyze_returns_json(analyzer):
    out = json.loads(analyzer.analyze("Kelly clamp would not lock."))
    assert {"sentences", "compound", "label", "entities", "issues", "keywords"} <= set(out)


def test_terms_and_collocations(site_data):
    neg = [t["term"] for t in site_data["terms"]["negative"]]
    assert "not" in neg  # negation survives the stopword policy
    colls = site_data["collocations"]
    assert all(c["count"] >= 3 for c in colls)  # frequency filter applied before PMI/LR
    assert {c["measure"] for c in colls} == {"likelihood_ratio", "pmi"}
    assert {c["n"] for c in colls} == {2, 3}
