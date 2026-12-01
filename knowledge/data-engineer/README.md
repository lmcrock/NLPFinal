# Data engineer knowledge base — OR Insight

Reference notes for the data engineer agent. They cover FDA MAUDE narratives via openFDA (CC0), gazetteer sources, and no-PHI rules. Synthetic staff feedback with fictional manufacturers is specified in `docs/03-dataset.md`.

Retrieved: 2026-12-01 (all notes). Network note: `api.fda.gov` and `open.fda.gov` were NOT reachable from the sandbox shell, so no query was executed. Pages were read through a scraping tool. Every example URL is "documented pattern, not executed", so smoke-test with `limit=1` first.

## Read order
1. [01-openfda-device-event.md](01-openfda-device-event.md): what MAUDE/openFDA device/event is, response shape, key fields and enumerations.
2. [02-openfda-query-syntax.md](02-openfda-query-syntax.md): search/AND/OR, ranges, `.exact`, `count`, `limit` ≤ 1000, `skip` ≤ 25000, `search_after`, errors.
3. [03-openfda-auth-limits-license.md](03-openfda-auth-limits-license.md): API key, 240/min, 1,000/day vs 120,000/day, CC0, attribution, GMDN exception.
4. [04-openfda-downloads.md](04-openfda-downloads.md): bulk zipped JSON, `download.json` manifest, quarterly partitions.
5. [05-maude-caveats-and-redaction.md](05-maude-caveats-and-redaction.md): no rates, 21 CFR 803.9, `(b)(4)`/`(b)(6)`, AEMS 2026.
6. [06-device-classification-and-gazetteer.md](06-device-classification-and-gazetteer.md): classification and 510(k) fields for INSTRUMENT/SUPPLY/EQUIPMENT/MANUFACTURER lists.
7. [07-deidentification-hipaa.md](07-deidentification-hipaa.md): HHS Safe Harbor 18 identifiers mapped to automated PHI checks.

## Top 8 facts to remember
- Endpoint `https://api.fda.gov/device/event.json`. The default returns 1 record. `limit` max 1000. `skip` max 25000 (26k hits max). Beyond that, use `search_after` (Link header) or downloads.
- Narrative = `mdr_text[].text` where `text_type_code == "Description of Event or Problem"`.
- `.exact` is needed for whole-phrase `count`. Only fields with `is_exact: true` have it, and `product_problems` is listed `is_exact: false`.
- Limits: 240 req/min; 1,000/day per IP without a key; 120,000/day per key. The auth page now says a key "is required", so get one.
- Data is CC0. Requested citation: "Data provided by the U.S. Food and Drug Administration (https://open.fda.gov)".
- FDA: MDR data "is not intended to be used ... to evaluate rates of adverse events". Show "share of reports" only.
- FDA leaves age, sex, weight, race and ethnicity unredacted. Drop `patient[]` and run our own Safe Harbor screen.
- MAUDE moved into FDA AEMS in 2026 (press release Mar 11, 2026; "by the end of May 2026"). The openFDA device/event was still updating weekly as of 2026-11-25.

## Unverified items (test before relying on them)
- Error JSON format/codes (404 `NOT_FOUND`, 400, 429): not on any doc page read.
- `NOT` operator support. `YYYYMMDD` vs `YYYY-MM-DD` in date ranges (docs show the dashed form). Whether `product_problems.exact` works.
- The exact number of device/event download partitions (page: 378 files; manifest extraction: 152, probably truncated). Per-file JSON wrapper shape.
- The third download method on /apis/downloads/. Whether openFDA device/event is now sourced from AEMS.
- Example product code `GAG` in 06 and panel placement of drapes and gowns.

## All source URLs
- https://open.fda.gov/apis/device/event/
- https://open.fda.gov/apis/device/event/how-to-use-the-endpoint/
- https://open.fda.gov/apis/device/event/example-api-queries/
- https://open.fda.gov/apis/device/event/searchable-fields/
- https://open.fda.gov/apis/device/event/download/
- https://open.fda.gov/fields/deviceevent.yaml
- https://open.fda.gov/fields/deviceclass.yaml
- https://open.fda.gov/fields/deviceclearance.yaml
- https://open.fda.gov/apis/
- https://open.fda.gov/apis/anatomy-of-a-response/
- https://open.fda.gov/apis/query-syntax/
- https://open.fda.gov/apis/query-parameters/
- https://open.fda.gov/apis/advanced-syntax/
- https://open.fda.gov/apis/dates-and-ranges/
- https://open.fda.gov/apis/missing-values/
- https://open.fda.gov/apis/wildcard-search/
- https://open.fda.gov/apis/paging/
- https://open.fda.gov/apis/authentication/
- https://open.fda.gov/license/
- https://open.fda.gov/terms/
- https://open.fda.gov/apis/downloads/
- https://open.fda.gov/data/downloads/
- https://api.fda.gov/download.json
- https://open.fda.gov/apis/device/classification/
- https://open.fda.gov/apis/device/classification/example-api-queries/
- https://open.fda.gov/apis/device/510k/
- https://www.fda.gov/medical-devices/mandatory-reporting-requirements-manufacturers-importers-and-device-user-facilities/manufacturer-and-user-facility-device-experience-database-maude
- https://www.fda.gov/news-events/press-announcements/fda-launches-new-adverse-event-look-tool
- https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files (search excerpt only)
- https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-803/subpart-A/section-803.9
- https://www.hhs.gov/hipaa/for-professionals/privacy/special-topics/de-identification/index.html
