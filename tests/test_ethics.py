"""Ethics scan over every published file (skill data-ethics-privacy)."""
from pathlib import Path

from ethics import scan_text

ROOT = Path(__file__).resolve().parents[1]


def test_scanner_catches_phi():
    assert "email" in scan_text("contact nurse@example.org")
    assert "ssn" in scan_text("ssn 123-45-6789")
    assert "age_tied" in scan_text("a 54-year-old patient")
    assert "banned_wording" in scan_text("the failure rate of this stapler")
    assert scan_text("The stapler misfired in OR 4 after 15 minutes.") == []


def test_published_text_is_clean(site_data):
    for c in site_data["comments"]:
        assert scan_text(c["text"]) == [], c["id"]


def test_site_wording(site_data):
    for f in list((ROOT / "site").glob("*.html")) + list((ROOT / "site").rglob("*.js")):
        text = f.read_text(encoding="utf-8").lower()
        assert "failure rate" not in text and "defect rate" not in text, f
    index = (ROOT / "site/index.html").read_text()
    assert "Build-time analysis — spaCy + NLTK, pre-computed during the Netlify build" in index
    assert "Live in-browser analysis — NLTK via Pyodide; spaCy does not run in the browser, so entities use the spaCy-exported gazetteer" in index
    assert "Synthetic data" in index


def test_pins_in_site_and_config():
    index = (ROOT / "site/index.html").read_text()
    worker = (ROOT / "site/worker.js").read_text()
    assert "chart.js@4.6.2" in index and "pyodide/v314.0.8/full/pyodide.mjs" in worker
    toml = (ROOT / "netlify.toml").read_text()
    assert 'publish = "site"' in toml and 'PYTHON_VERSION = "3.12"' in toml and "ca-bundle" not in toml
    req = (ROOT / "requirements.txt").read_text()
    assert "spacy==3.8." in req and "en_core_web_sm-3.8.0-py3-none-any.whl" in req
