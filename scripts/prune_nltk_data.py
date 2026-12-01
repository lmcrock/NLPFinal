"""Trim site/nltk_data to what OR Insight uses (owner: deploy-engineer / Remy).

Keeps English punkt_tab, English stopwords and vader_lexicon.zip; removes the
duplicate .zip archives the downloader leaves next to unzipped folders and the
other languages. Shrinks site/nltk_data.zip (downloaded by the browser for the
Pyodide live analyzer) from ~9 MB to well under 1 MB.

Usage: python scripts/prune_nltk_data.py [site/nltk_data]
"""
import shutil
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "site/nltk_data")
for z in (root / "tokenizers" / "punkt_tab.zip", root / "corpora" / "stopwords.zip"):
    if z.exists():
        z.unlink()
punkt = root / "tokenizers" / "punkt_tab"
for d in punkt.iterdir() if punkt.exists() else []:
    if d.is_dir() and d.name != "english":
        shutil.rmtree(d)
stop = root / "corpora" / "stopwords"
for f in stop.iterdir() if stop.exists() else []:
    if f.is_file() and f.name not in ("english", "README"):
        f.unlink()
print(f"[prune_nltk_data] kept: {sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())}")
