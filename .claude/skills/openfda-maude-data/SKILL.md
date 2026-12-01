---
name: openfda-maude-data
description: "Pulling, filtering and cleaning FDA MAUDE device-problem reports via the openFDA device/event API and bulk downloads. Use when writing ingest_maude.py, querying openFDA, or interpreting MAUDE fields."
metadata:
  primary-owners: ["data-engineer"]
  working-knowledge: ["spacy-expert", "viz-specialist"]
---

# openFDA MAUDE data handling

**Primary owner(s):** data-engineer · **Also used by:** spacy-expert, viz-specialist

## Rules
- Endpoint `https://api.fda.gov/device/event.json`; `limit` ≤ 1000, `skip` ≤ 25000 (use `search_after` via the `Link` header beyond that). openFDA now states an API key is required: use one (`api_key=`; 120,000/day). Large pulls → bulk downloads.
- Dates in the documented form `date_received:[2024-01-01+TO+2025-12-31]`; `product_problems` has no `.exact`.
- MAUDE keeps age/sex/weight/race/ethnicity unredacted, so the PHI scan is mandatory. Never keep 510(k) `contact`; never use GMDN terms.
- Smoke test first: `?limit=1`. Filter `event_type:"Malfunction"`, surgical device keywords, a date range.
- Keep only: report id, `date_received`, `device[].generic_name/brand_name/manufacturer_d_name/device_report_product_code/openfda.*`, `product_problems`, and `mdr_text[]` where `text_type_code` = "Description of Event or Problem". **Drop the `patient` array and everything else.**
- Strip `(b)(4)`/`(b)(6)`, dedupe on normalized-text hash, record counts at each step.
- Ingest runs **offline from the Netlify build** (maintainer machine), writing a dated `data/raw/maude_snapshot_<YYYYMMDD>.jsonl` that is committed.
- Data is CC0; MDRs are unverified and **cannot** support failure rates or device comparisons.

## References
`docs/03-dataset.md` §1–2, `knowledge/data-engineer/`.
