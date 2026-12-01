"""Synthetic data, gold set and optional MAUDE tool (skill synthetic-data-generation)."""
import json
from pathlib import Path

import make_synthetic
from build_patterns import FICTIONAL_MANUFACTURER_NAMES, ITEMS

ROOT = Path(__file__).resolve().parents[1]
RECS = [json.loads(l) for l in (ROOT / "data/synthetic/feedback.jsonl").read_text().splitlines()]


def test_volume_and_flags():
    assert 1200 <= len(RECS) <= 1500
    assert all(r["is_synthetic"] is True and r["source"] == "synthetic" for r in RECS)
    assert len({r["id"] for r in RECS}) == len(RECS)


def test_reproducible_byte_identical():
    regen = make_synthetic.generate(len(RECS))
    lines = [json.dumps(r, ensure_ascii=False, sort_keys=True) for r in regen]
    assert "\n".join(lines) + "\n" == (ROOT / "data/synthetic/feedback.jsonl").read_text()


def test_fictional_manufacturers_only():
    makers = {r["manufacturer"] for r in RECS if r["manufacturer"]}
    assert makers <= set(FICTIONAL_MANUFACTURER_NAMES)
    for brand in ["Medtronic", "Ethicon", "Stryker", "Vicryl", "LigaSure", "Harmonic", "Bair Hugger", "Covidien"]:
        assert not any(brand.lower() in r["text_raw"].lower() for r in RECS), brand


def test_item_ids_exist_in_gazetteer():
    ids = {i["id"] for i in ITEMS}
    assert {r["item_id"] for r in RECS if r["item_id"]} <= ids


def test_balance_and_workflow_share():
    from collections import Counter
    pol = Counter(r["template_polarity"] for r in RECS)
    assert 0.45 <= pol["negative"] / len(RECS) <= 0.6
    assert 0.07 <= sum(r["category"] == "workflow" for r in RECS) / len(RECS) <= 0.15


def test_gold_set():
    gold = [json.loads(l) for l in (ROOT / "data/gold/gold_labels.jsonl").read_text().splitlines()]
    sample = [json.loads(l) for l in (ROOT / "data/gold/sample.jsonl").read_text().splitlines()]
    assert 150 <= len(gold) <= 200 and {g["id"] for g in gold} == {s["id"] for s in sample}
    assert {g["sentiment"] for g in gold} == {"positive", "neutral", "negative"}
    by_id = {r["id"]: r for r in RECS}
    for g in gold:
        for surface, label in g["entities"]:
            assert surface in by_id[g["id"]]["text_raw"]
            assert label in {"INSTRUMENT", "SUPPLY", "EQUIPMENT", "MANUFACTURER"}


def test_ingest_maude_exits_cleanly_without_key(monkeypatch, capsys):
    import ingest_maude
    monkeypatch.delenv("OPENFDA_API_KEY", raising=False)
    assert ingest_maude.main([]) == 0
    assert "skipping" in capsys.readouterr().out


def test_ingest_maude_drops_patient_data():
    import ingest_maude
    raw = {"event_type": "Malfunction", "report_number": "123", "date_received": "20250102",
           "patient": [{"patient_age": "54", "patient_sex": "F"}],
           "device": [{"generic_name": "STAPLER", "manufacturer_d_name": "ACME"}],
           "mdr_text": [{"text_type_code": "Description of Event or Problem", "text": "THE STAPLER MISFIRED (B)(6)."}]}
    rec = ingest_maude.to_record(raw)
    assert "patient" not in rec and "(B)(6)" not in rec["text_raw"] and rec["is_synthetic"] is False
