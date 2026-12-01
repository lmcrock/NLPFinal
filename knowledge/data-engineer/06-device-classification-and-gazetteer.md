# 06 — openFDA device/classification and device/510k for the gazetteer

Sources:
- https://open.fda.gov/apis/device/classification/
- https://open.fda.gov/apis/device/classification/example-api-queries/
- https://open.fda.gov/fields/deviceclass.yaml (field spec for classification)
- https://open.fda.gov/apis/device/510k/
- https://open.fda.gov/fields/deviceclearance.yaml (field spec for 510(k))
- https://api.fda.gov/download.json (file sizes / record counts)

Retrieved: 2026-12-01

## device/classification
- Endpoint: `https://api.fda.gov/device/classification.json`. Source: FDA Product Classification Database. Updated **monthly**. Coverage "1976 to 2026-11-23".
- Quote: "FDA has established classifications for approximately 1,700 different generic types of devices and grouped them into 16 medical specialties referred to as panels." "The name and product code identify the generic category of a device for FDA."
- Bulk file: `device-classification-0001-of-0001.json.zip`, 3.13 MB, **7,106 records**, so the whole set is one download.

| Field | exact | Notes |
|---|---|---|
| `device_name` | yes | Generic device-type name per the overview. (YAML text oddly says "proprietary name, or trade name, of the cleared device". Treat it as the generic category name and check samples.) |
| `product_code` | no | "A three-letter identifier assigned to a device category ... Occasionally these codes are changed over time." Joins to `device[].device_report_product_code` in MAUDE. |
| `medical_specialty` | no | 2-letter panel code. `SU` = "General, Plastic Surgery"; also `AN` Anesthesiology, `OR` Orthopedic, `CV` Cardiovascular, `GU` Gastroenterology, Urology, `OB` Obstetrics/Gynecology, `EN` Ear, Nose, Throat, `NE` Neurology, `HO` General Hospital, `RA` Radiology, `OP` Ophthalmic, `DE` Dental, `PM` Physical Medicine, plus lab panels (CH, HE, IM, MG, MI, PA, TX). |
| `medical_specialty_description` | yes | Human-readable form. Quote: "& and and have been removed from the descriptions as they conflicted with the API syntax". |
| `device_class` | no | `1`,`2`,`3`,`U`,`N`,`F` |
| `regulation_number` | yes | 21 CFR 862–892 section, e.g. `878.4800` |
| `definition` | no | Compositional definition text (good for synonyms) |
| `implant_flag`, `life_sustain_support_flag`, `gmp_exempt_flag` | no | `Y`/`N` |
| `review_panel`, `submission_type_id`, `third_party_flag`, `summary_malfunction_reporting`, `unclassified_reason`, `review_code` | | admin |
| `openfda.fei_number`, `openfda.k_number`, `openfda.registration_number` | | joins |

Documented examples: `search=regulation_number:872.6855&limit=1`; `search=product_code:LWP&limit=1`; `count=openfda.fei_number`.

## device/510k
- Endpoint: `https://api.fda.gov/device/510k.json`. Source: 510(k) Clearances. Updated **monthly**. Coverage "1976 to 2026-11-16".
- Bulk file: `device-510k-0001-of-0001.json.zip`, 238.33 MB, **176,830 records**.

| Field | exact | Notes |
|---|---|---|
| `applicant` | yes | "The manufacturer of record or third party who submits a 510(k) ... before Aug 14, 2014, this could be either the manufacturer ..., the third party OR the consultant; after Aug 14, 2014, it is always the manufacturer." |
| `device_name` | yes | "proprietary name of the cleared device (trade name)" |
| `product_code` | no | joins to classification and to MAUDE |
| `k_number` | yes | `K...` 510(k), `DEN...` De Novo, `BK...` CBER |
| `decision_date` | no | date of final decision |
| `decision_code` / `decision_description` | yes | substantial-equivalence decision |
| `advisory_committee` / `advisory_committee_description` | yes | 2-letter panel (e.g. `GU`). The description also has `&`/`and` removed. |
| `review_advisory_committee`, `clearance_type`, `contact`, `address_1/2`, `city`, `state`, `zip_code`, `postal_code`, `country_code` | | `contact` is a named person: **do not keep it** |
| `openfda.device_name`, `openfda.medical_specialty_description`, ... | yes | classification join |

## Example queries (pattern-based, not executed)
```text
# all General & Plastic Surgery device types (≈ hundreds; page with limit=1000)
https://api.fda.gov/device/classification.json?search=medical_specialty:SU&limit=1000
# same, by description (quotes needed for the comma/space)
https://api.fda.gov/device/classification.json?search=medical_specialty_description:"General,+Plastic+Surgery"&limit=1000
# manufacturer name variants for surgical staplers' product codes
https://api.fda.gov/device/510k.json?search=product_code:GAG&count=applicant.exact
```
(`GAG` is used here as an illustrative product code; **look up actual stapler codes** from classification `device_name:stapler`. The code is unverified.)

## Gotchas
- Surgical items span several panels: SU, plus OR (orthopedic instruments), AN (anesthesia), HO (general hospital: gowns, drapes, sponges?), GU, OB, CV, NE, EN. Don't filter to SU only. **Unverified:** which panel holds drapes and gowns; check by `device_name` search.
- `device_name` in classification is often a long regulatory phrase ("Staple, implantable", "Electrosurgical, cutting & coagulation & accessories"). It needs normalization and inversion ("implantable staple") before PhraseMatcher use.
- `&`/`and` were stripped from the specialty descriptions, so exact-match on the human text is fragile. Prefer the 2-letter `medical_specialty` code.
- `applicant` before Aug 2014 may be a consultant, not the manufacturer. Filter or weight by `decision_date >= 2014-08-14`.
- 510(k) `device_name` values are trade names (brands). Don't put them in the synthetic generator (see docs/03 rule 4).
- Product codes change over time, so join MAUDE by product code but expect some misses.

## Applying this in OR Insight
- Download the classification file (7,106 rows) once. Keep rows with `medical_specialty in {SU, OR, AN, HO, GU, OB, CV, NE, EN}`, review them, and map them to `INSTRUMENT`/`SUPPLY`/`EQUIPMENT`. Write `data/patterns/or_patterns.jsonl` and `or_gazetteer.json`.
- Use `product_code` → category as the MAUDE record category when the gazetteer misses (via `device_report_product_code`).
- Build the MANUFACTURER list from MAUDE `manufacturer_d_name` (primary) plus 510(k) `applicant` (post-2014). Normalize by lowercasing, stripping `inc|llc|corp|co|ltd|gmbh|l.p.` and punctuation, then deduplicating.
- Never store 510(k) `contact`, addresses or names of people. Store org names only.
- Fictional synthetic manufacturer names must NOT collide with any normalized `applicant` / `manufacturer_d_name`. Add a unit test for this.
