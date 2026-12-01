"""Shared normalization regression tests (skill text-normalization)."""
from textnorm import clean, normalize, spacy_text, strip_boilerplate


def test_or_room_vs_conjunction():
    assert normalize("OR 4 was delayed") == "or_room_4 was delayed"
    assert normalize("clamp or scissors") == "clamp or scissors"
    assert normalize("The OR was cold") == "The operating_room was cold"


def test_redactions_stripped():
    assert clean("Event at (b)(6) site (b)(4).") == "Event at site ."
    assert "(b)" not in normalize("Reported by (b) (6) staff")


def test_abbreviations_and_sizes():
    out = normalize("SPD sent the lap chole tray; pt fine. 3-0 suture and #10 blade")
    assert "sterile_processing" in out and "laparoscopic_cholecystectomy" in out
    assert "patient" in out and "size_3_0" in out and "no_10 blade" in out


def test_all_caps_sentence_cased_same_length():
    raw = "IT WAS REPORTED THAT THE STAPLER MISFIRED. THE DEVICE WAS NOT RETURNED IN OR 3."
    s = spacy_text(raw)
    assert len(s) == len(clean(raw))
    assert s.startswith("It was reported that the stapler misfired. The device")
    assert "OR 3" in s


def test_mixed_case_untouched():
    assert spacy_text("The Kelly clamp was loose.") == "The Kelly clamp was loose."


def test_boilerplate():
    text, n = strip_boilerplate("IT WAS REPORTED THAT the stapler jammed. The device was not returned for evaluation.")
    assert n == 2 and text.lower().startswith("the stapler jammed")


def test_caps_or_conjunction_vs_room():
    from textnorm import normalize
    assert "operating_room" not in normalize("STAPLER DID NOT FIRE OR JAMMED DURING CASE")
    assert "operating_room" in normalize("STAPLER DELAY IN THE OR TODAY")
    assert "or_room_4" in normalize("STAPLER DELAY IN OR 4 TODAY")
