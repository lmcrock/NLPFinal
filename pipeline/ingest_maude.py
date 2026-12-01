"""OPTIONAL offline openFDA MAUDE ingest (owner: data-engineer / Dex).

This script is NEVER run by the Netlify build. A maintainer may run it on a
machine with network access and an openFDA API key to produce a dated,
committed snapshot ``data/raw/maude_snapshot_<YYYYMMDD>.jsonl``. The build
then picks up the newest snapshot if one exists; otherwise the app runs on
synthetic data alone and the UI says so.

* Without ``OPENFDA_API_KEY`` or without network it prints why and exits 0,
  so it can never block a build or a test run.
* Keeps only Malfunction reports and device fields + the "Description of
  Event or Problem" narrative. The ``patient`` array and every other field are
  dropped. ``(b)(4)``/``(b)(6)`` redactions are stripped. Records are
  de-duplicated on a normalized-text hash and PHI-scanned.
* MAUDE reports are unverified and cannot be used to estimate how often a
  device malfunctions (FDA caveat). Use "share of reports" wording only.

Usage: ``OPENFDA_API_KEY=... python pipeline/ingest_maude.py --limit 300``
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from ethics import scan_text  # noqa: E402
from textnorm import clean, normalize  # noqa: E402

API = "https://api.fda.gov/device/event.json"
KEYWORDS = ["stapler", "trocar", "electrosurgical", "scissors", "forceps", "retractor", "suture",
            "surgical drape", "surgical gown", "insufflator", "tourniquet"]


def build_url(api_key: str, keyword: str, limit: int) -> str:
    search = f'event_type:"Malfunction" AND device.generic_name:"{keyword}" AND date_received:[20240101 TO 20251231]'
    q = {"search": search, "limit": str(min(limit, 1000)), "api_key": api_key}
    return API + "?" + urllib.parse.urlencode(q)


def to_record(raw: dict) -> dict | None:
    """Map one openFDA event to the unified schema (device fields only)."""
    narrative = " ".join(
        t.get("text", "") for t in raw.get("mdr_text", [])
        if t.get("text_type_code") == "Description of Event or Problem"
    ).strip()
    if not narrative or raw.get("event_type") != "Malfunction":
        return None
    dev = (raw.get("device") or [{}])[0]
    text = clean(narrative)
    rid = str(raw.get("report_number") or raw.get("mdr_report_key") or hashlib.sha1(text.encode()).hexdigest()[:12])
    return {
        "id": f"MAUDE-{rid}",
        "source": "maude",
        "is_synthetic": False,
        "date": _iso(raw.get("date_received")),
        "category": "unknown",
        "item": dev.get("generic_name"),
        "manufacturer": dev.get("manufacturer_d_name"),
        "product_problems": raw.get("product_problems", []),
        "role": None,
        "service_line": None,
        "rating": None,
        "text_raw": text,
        "text_norm": normalize(text),
    }


def _iso(d: str | None) -> str | None:
    if not d or len(d) != 8:
        return None
    return f"{d[:4]}-{d[4:6]}-{d[6:]}"


def fetch(url: str, timeout: float = 15.0) -> list[dict]:
    with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 (fixed https host)
        return json.load(resp).get("results", [])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=100, help="records per keyword (<= 1000)")
    args = ap.parse_args(argv)
    key = os.environ.get("OPENFDA_API_KEY", "").strip()
    if not key:
        print("[ingest_maude] OPENFDA_API_KEY not set: skipping (optional tool; the build uses synthetic data).")
        return 0
    rows, seen = [], set()
    for kw in KEYWORDS:
        try:
            results = fetch(build_url(key, kw, args.limit))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"[ingest_maude] openFDA unreachable ({exc}); no snapshot written. Exiting cleanly.")
            return 0
        for raw in results:
            rec = to_record(raw)
            if not rec:
                continue
            h = hashlib.sha1(rec["text_norm"].lower().encode()).hexdigest()
            if h in seen or scan_text(rec["text_raw"]):
                continue
            seen.add(h)
            rows.append(rec)
    if not rows:
        print("[ingest_maude] no records kept; no snapshot written.")
        return 0
    out = ROOT / "data" / "raw" / f"maude_snapshot_{dt.date.today():%Y%m%d}.jsonl"
    with out.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"[ingest_maude] wrote {len(rows)} records -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
