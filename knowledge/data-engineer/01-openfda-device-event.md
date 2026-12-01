# 01 — openFDA Device Adverse Event endpoint (MAUDE)

Sources:
- https://open.fda.gov/apis/device/event/
- https://open.fda.gov/apis/device/event/how-to-use-the-endpoint/
- https://open.fda.gov/apis/device/event/example-api-queries/
- https://open.fda.gov/apis/device/event/searchable-fields/ (page renders its field list client-side; the scrape returned no field text, so the YAML below was used instead)
- https://open.fda.gov/fields/deviceevent.yaml (the field spec behind the searchable-fields page)
- https://open.fda.gov/apis/anatomy-of-a-response/

Retrieved: 2026-12-01

## What it is
- Base endpoint: `https://api.fda.gov/device/event.json` (HTTPS only).
- Source: MAUDE (Manufacturer and User Facility Device Experience). openFDA "annotates the original records with special fields and converts the data into JSON".
- Quote: MAUDE "contains medical device adverse event reports submitted by mandatory reporters—manufacturers, importers and device user facilities—and voluntary reporters such as health care professionals, patients, and consumers."
- Key Facts box (as of retrieval): time period covered in the API "2009 to 2026-11-25"; update frequency "Weekly".
  - The same page also says the data "covers publically releasable records submitted to the FDA from about 1992 to the present", and the bulk download manifest has partitions back to 1994 Q4. So the 2009 figure applies to the API, and bulk files go back further.
- The default response is ONE record. Quote: "If no limit is set, the API will return one matching record." Max `limit` = 1000.

## Response shape (non-count queries)
- `meta.disclaimer`, `meta.license`, `meta.last_updated` (date the API was last updated, *not* the newest record), `meta.results.skip`, `meta.results.limit`, `meta.results.total`.
- `results[]` = array of report records.

## Key fields (from deviceevent.yaml; `is_exact` = whether a `.exact` variant exists)
| Field | Type | exact | Notes (verbatim or close) |
|---|---|---|---|
| `mdr_report_key` | string | yes | "A unique identifier for a report." Use it as our stable ID. |
| `report_number` | string | yes | Mfr format `1234567-2013-00001`. "The field is empty when a user facility submits a report." |
| `date_received` | string, format date | no | "Date the report was received by the FDA." |
| `event_type` | string | yes | one_of: `Death`, `Injury (IN)`, `Injury (IL)`, `Injury (IJ)`, `Malfunction`, `No answer provided`, `Other` |
| `report_source_code` | string | yes | `Distributor report`, `Manufacturer report`, `User facility report`, `Voluntary report` |
| `type_of_report` | array | yes | `Initial submission`, `Followup`, `Extra copy received`, `Other information submitted` |
| `source_type` | array | yes | e.g. `Health Professional`, `User facility`, `Literature`, `Consumer`... |
| `adverse_event_flag` | string | yes | `Y`/`N`: suspected adverse outcome in a patient |
| `product_problem_flag` | string | yes | `Y` = "about the quality, performance, or safety of a device—for example, defects or malfunctions" |
| `product_problems` | array of string | **no** | "The product problems that were reported to the FDA..." (FDA device-problem terms) |
| `mdr_text[].text` | string | yes | "Narrative text or problem description." |
| `mdr_text[].text_type_code` | string | yes | one_of: `Description of Event or Problem`, `Manufacturer Evaluation Summary`, `Additional Manufacturer Narrative` |
| `device[].generic_name` | string | yes | "generic or common name of the suspect medical device (e.g. urological catheter...)" |
| `device[].brand_name` | string | yes | Trade name. "If the suspect device is a reprocessed single-use device, this field will contain `NA`." |
| `device[].manufacturer_d_name` | string | yes | "Device manufacturer name." (Section D) |
| `device[].device_report_product_code` | string | yes | "Three-letter FDA Product Classification Code" |
| `device[].model_number` | string | yes | label model number |
| `device[].openfda.device_name` | string | yes | joined from classification data |
| `device[].openfda.medical_specialty_description` | string | yes | Regulation medical specialty. "Class 3 devices lack" this field |
| `device[].openfda.device_class` | string | no | `1`,`2`,`3`,`F`(HDE),`N`,`U` |

- The `Description of Event or Problem` text type is defined as the problem "in sufficient detail so that the circumstances surrounding the defect or malfunction ... can be understood. For patient adverse events, may include ... a summary of all relevant clinical information ... This section may also contain information about surgical procedures and laboratory tests." It is redacted by FDA (see 05), but it can still contain clinical narrative.
- Other top-level keys exist that we do NOT need. Several are contact or address PII-ish fields: `manufacturer_contact_f_name`, `manufacturer_contact_l_name`, `manufacturer_contact_phone_number`, `distributor_*` addresses, `manufacturer_g1_*`, `reporter_occupation_code`, `event_location`, `health_professional`, plus the `patient[]` array (`patient_age`, `patient_sex`, `patient_weight`, `patient_race`, `patient_ethnicity`, `patient_problems`, `sequence_number_outcome`, `sequence_number_treatment`, ...).

## Example queries (documented patterns)
```text
# documented example (how-to page)
https://api.fda.gov/device/event.json?search=device.generic_name:x-ray&limit=5
# documented example: count event types for x-ray devices (.exact required for whole-phrase counts)
https://api.fda.gov/device/event.json?search=device.generic_name:x-ray&count=event_type.exact
# ours (pattern-based; NOT executed, api.fda.gov is blocked from this sandbox)
https://api.fda.gov/device/event.json?search=device.generic_name:stapler+AND+event_type:Malfunction+AND+date_received:[2024-01-01+TO+2025-12-31]&limit=100
```
- From the example page: "The suffix .exact is required by openFDA to count the unique full phrases in the field `event_type`. Without it ... *No answer provided* would be counted as separate values, No and answer and provided."

## Responsible-use statements (quote)
- "a causal relationship cannot be established between product and reactions listed in a report."
- "adverse event reports represent a small percentage of total usage numbers of a product. Common products may have a higher number of adverse events due to the higher total number of people using the product."
- "the incidence or prevalence of an event cannot be determined from this reporting system alone".

## Gotchas
- `device`, `mdr_text`, `patient` are ARRAYS. One report can have several devices and several narratives. Iterate and do not assume `[0]`.
- `product_problems` is marked `is_exact: false` in the YAML, so `count=product_problems.exact` (used in docs/03) may not work. **Unverified**: smoke-test both `count=product_problems` and `count=product_problems.exact`.
- `date_received` comes back as a `YYYYMMDD` string in records (commonly observed, **unverified** here). Normalize it to ISO `YYYY-MM-DD`.
- `brand_name` = `NA` for reprocessed single-use devices. Do not treat it as a real brand.
- `openfda.*` sub-objects are joined annotations and can be missing or empty when the product code doesn't match.
- The searchable-fields HTML page didn't render in the scraper. Use the YAML at `/fields/deviceevent.yaml` as the source of truth.

## Applying this in OR Insight
- Keep only: `mdr_report_key`, `date_received`, `event_type`, `product_problems`, `mdr_text[]` (`text`, `text_type_code`), `device[]` (`generic_name`, `brand_name`, `manufacturer_d_name`, `device_report_product_code`, `openfda.device_name`, `openfda.medical_specialty_description`). Drop `patient[]` and all contact, address and reporter fields at ingest.
- Use `text_type_code == "Description of Event or Problem"` as `text_raw`. Keep `Manufacturer Evaluation Summary` / `Additional Manufacturer Narrative` only behind a flag.
- Filter `event_type:Malfunction` (plus optionally `product_problem_flag:Y`) to stay on device performance, not patient harm.
- `id = "MAUDE-" + mdr_report_key`. Use `product_problems` as weak labels for the ISSUE evaluation.
- Before any bulk pull, run a `limit=1` smoke test and log `meta.results.total`, `meta.last_updated`, and the actual date string format.
