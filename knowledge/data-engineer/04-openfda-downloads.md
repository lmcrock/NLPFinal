# 04 — openFDA bulk downloads

Sources:
- https://open.fda.gov/apis/downloads/
- https://open.fda.gov/data/downloads/
- https://open.fda.gov/apis/device/event/download/
- https://api.fda.gov/download.json (manifest; read via a scraper and summarized by an LLM extraction step)
- https://open.fda.gov/apis/paging/

Retrieved: 2026-12-01

## Key facts (apis/downloads)
- "Downloads are broken into parts. Some categories have millions of records ... the data are broken up into many small parts ... Each file is a zipped JSON file."
- "To keep your downloaded data up to date, you need to re-download the data every time it is updated." Quote: "it is possible that every record has changed, due to corrections or enhancements. That means that you cannot simply download 'new' files".
- Ways to download:
  - manually from https://open.fda.gov/data/downloads/ or each endpoint's download page;
  - programmatically: "A json containing links to all downloadable files is available at https://api.fda.gov/download.json. The data files are hosted at https://download.open.fda.gov/."
  - The page says "three ways", but only two were captured in the scrape. **The third is unverified.**
- The endpoint download page says: "Records are represented in the same format as API calls to this endpoint." The paging page recommends downloads plus `jq` for large result sets.

## device/event download page (as of retrieval)
- "There are **378** files, last updated on **2026-11-30**." (data/downloads showed an export date of 2026-11-27, so the pages lag each other slightly.)

## download.json manifest structure
- Top level: `meta`, `results`.
- `results.device.event` has `export_date`, `total_records`, `partitions[]`.
- Each partition has `display_name`, `file`, `size_mb` (string), `records` (int). Examples:
```json
{"display_name": "2025 Q4 (part 1 of 8)",
 "file": "https://download.open.fda.gov/device/event/2025q4/device-event-0001-of-0008.json.zip",
 "size_mb": "72.90", "records": 95000}
{"display_name": "1994 Q4 (all)",
 "file": "https://download.open.fda.gov/device/event/1994q4/device-event-0001-of-0001.json.zip",
 "size_mb": "0.92", "records": 2079}
```
- device/event is partitioned **by quarter** (`YYYYqN/`) and then split into numbered parts `device-event-000k-of-000n.json.zip` (the example part holds 95,000 records).
- Single-file datasets:
  - classification: `https://download.open.fda.gov/device/classification/device-classification-0001-of-0001.json.zip` (3.13 MB, 7,106 records)
  - 510(k): `https://download.open.fda.gov/device/510k/device-510k-0001-of-0001.json.zip` (238.33 MB, 176,830 records)
- **Unverified:** the extraction counted 152 device.event partitions in the manifest, while the HTML page says 378 files. The extraction was probably truncated. Count `len(partitions)` yourself.
- **Unverified (general knowledge):** each unzipped file is one JSON object `{"meta": {...}, "results": [ ... ]}`, like an API page. Confirm on the first file.

## Gotchas
- Recent quarters are large (≈73 MB zipped per 95k-record part, several parts per quarter), and the full device/event set is many GB. Only download the quarters you need.
- `download.open.fda.gov` is a different host from `api.fda.gov` and may need its own network allowlist entry. Both hosts were unreachable from the research sandbox.
- Files are rewritten on every update, so "incremental" sync is not supported. Pin an `export_date` for reproducibility.
- Filtering to surgical devices requires streaming JSON parsing (e.g. `ijson`) or `jq`. Loading a 95k-record file with `json.load` is fine, but don't load all of them at once.
- `size_mb` is a string; cast it before summing.

## Applying this in OR Insight
- Default path: the API with keyword and date windows (2–5k narratives is well within limits). Downloads are the fallback for larger pulls or when hitting the 26k paging cap.
- If using downloads: fetch `download.json`, select `results.device.event.partitions` for e.g. 2024q1–2025q4, then stream-filter on `device[].generic_name` / `device_report_product_code` and `event_type == "Malfunction"`.
- Download the single classification and 510(k) files once for the gazetteer (see 06). That is cheaper than paging the API.
- Record `export_date`, the file URLs and SHA-256 hashes in `data/raw/MANIFEST.json` for reproducibility. Do not commit the raw zips; add them to `.gitignore`.
