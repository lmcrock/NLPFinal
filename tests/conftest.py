"""Shared pytest fixtures (owner: qa-engineer / Vera)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "pipeline", ROOT / "site" / "py"):
    sys.path.insert(0, str(p))
DATA = ROOT / "site" / "data"


@pytest.fixture(scope="session")
def analyzer():
    import nltk_stage
    import live_analyzer
    nltk_stage.setup()
    return live_analyzer


@pytest.fixture(scope="session")
def nlp():
    import spacy_stage
    nlp, matcher = spacy_stage.load_nlp()
    return nlp


@pytest.fixture(scope="session")
def matcher(nlp):
    import spacy_stage
    return spacy_stage.load_nlp()[1]


@pytest.fixture(scope="session")
def site_data():
    """Run the real build once if site/data is missing, then load every contract file."""
    if not (DATA / "summary.json").exists():
        subprocess.run([sys.executable, str(ROOT / "pipeline" / "build_site_data.py")], check=True)
    names = ["summary", "comments", "entities", "manufacturers", "issues", "terms", "collocations",
             "linguistics", "eval", "or_lexicon", "or_gazetteer", "or_catalog"]
    return {n: json.loads((DATA / f"{n}.json").read_text(encoding="utf-8")) for n in names}
