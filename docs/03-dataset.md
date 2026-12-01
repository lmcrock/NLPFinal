# 03 — Dataset Plan: Public FDA Data + Synthetic OR Staff Feedback

> Constraint: **no private hospital data and no patient information.** Everything below is public-domain government data or synthetic text we generate ourselves.
> Research date: 2026-11-30.

## TL;DR

1. **No public corpus of OR staff feedback about surgical supplies exists** (we found none). Hospitals keep value-analysis committee notes and staff surveys internal.
2. The best **real, free, public** text is the **FDA MAUDE** database of medical device problem reports, available through the **openFDA Device Adverse Event API**. Its free-text narratives describe instruments misfiring, breaking, leaking and so on. The data is **public domain (CC0 1.0)**.
3. MAUDE is written in *reporter/manufacturer voice*, not *staff-feedback voice*. So we **add realistic synthetic OR staff feedback**, generated with a seeded, reproducible template engine and clearly flagged `is_synthetic: true`.
4. openFDA **device classification / 510(k) / recall** endpoints supply **device names and manufacturer names** to build the spaCy gazetteer ([02](02-spacy.md)).

| Source | Role in OR Insight | Volume target | License |
|---|---|---|---|
| openFDA `device/event` (MAUDE) | Real complaint narratives about surgical devices | 2,000–5,000 narratives | CC0 (public domain) |
| openFDA `device/classification` | Device names and product codes → `INSTRUMENT`/`EQUIPMENT` gazetteer | All surgery-related rows | CC0 |
| openFDA `device/recall` (optional) | `reason_for_recall` text for a "recalls" panel | A few hundred | CC0 |
| Synthetic staff feedback (ours) | Staff-voice comments with role, service line, rating | 1,000–2,000 comments | Ours (MIT/CC-BY, team's choice) |
| Hand-labeled gold set (ours) | Evaluation of VADER and the entity ruler | 150–200 comments | Ours |

---

## 1. openFDA Device Adverse Event API (MAUDE)

- **What:** Medical device reports (MDRs) submitted to FDA by manufacturers, importers and user facilities (hospitals), plus voluntary reports. Exposed by openFDA at `https://api.fda.gov/device/event.json`.
- **License:** openFDA content is public domain under a **CC0 1.0** dedication ("unless otherwise noted").
- **Privacy:** FDA redacts the narrative ("Event or Problem Description") under **21 CFR 803.9** before release. Patient identifiers are removed, and redactions appear as tokens like `(b)(6)`. We still **only keep device fields and narrative text** and drop all patient sub-records (see §4).
- **Limits (openFDA docs):**
  - `limit` max **1000** per request, `skip` max **25000**
  - Without API key: **240 requests/min and 1,000 requests/day per IP**
  - With a free API key: 240 requests/min and **120,000 requests/day per key**
  - For large pulls, use the **bulk JSON downloads** at https://open.fda.gov/data/downloads/ instead of paging.
- **Update 2026-12-01** (see `knowledge/data-engineer/`):
  - openFDA's authentication page now says "An API key is required to make calls to the openFDA API". **Get a free key and treat it as required.**
  - `product_problems` has **no `.exact`** variant in the field spec. In the smoke test, try `count=product_problems` both with and without `.exact`.
  - The documented date-range form is `[2004-01-01+TO+2005-01-01]`. The `YYYYMMDD` form used below is unverified; prefer the documented form.
  - FDA leaves **age, sex, weight, race and ethnicity** in MAUDE reports, so our own PHI screen and dropping the `patient` array are both required.
  - Never keep the 510(k) `contact` field (a person's name). Don't use GMDN terms from UDI data (they need a GMDN Agency licence).
- **Heads-up:** FDA has said MAUDE data is moving into its **Adverse Event Monitoring System (AEMS)** during 2026. The openFDA endpoint is the stable interface to code against, but check the FDA MAUDE page if anything stops working.

### Useful fields

| Field | Use |
|---|---|
| `mdr_text[].text` + `mdr_text[].text_type_code` | Narrative. Keep `"Description of Event or Problem"`. `"Additional Manufacturer Narrative"` is optional (mostly investigation boilerplate). |
| `device[].generic_name`, `device[].brand_name` | Item name → validation for `INSTRUMENT`/`SUPPLY`/`EQUIPMENT` tags |
| `device[].manufacturer_d_name` | Manufacturer → `MANUFACTURER` gazetteer and per-manufacturer dashboard |
| `device[].device_report_product_code`, `device[].openfda.device_name`, `device[].openfda.medical_specialty_description` | Filter to surgical specialties and categorize |
| `product_problems` | FDA's coded problem list (e.g. "Misfire", "Break") → **free weak labels** to compare against our `ISSUE` extraction |
| `date_received`, `event_type` | Time trends. Event type: Malfunction / Injury / Death / Other. **Use Malfunction only** to stay on device performance, not patient harm. |

### Example queries

```text
# Surgical staplers, malfunction reports, 2024–2025, 100 at a time
https://api.fda.gov/device/event.json?search=device.generic_name:"stapler"+AND+event_type:"Malfunction"+AND+date_received:[2024-01-01+TO+2025-12-31]&limit=100

# Top manufacturers for a device type (count endpoint, no narratives)
https://api.fda.gov/device/event.json?search=device.generic_name:"stapler"&count=device.manufacturer_d_name.exact

# FDA's own problem codes for a device type
https://api.fda.gov/device/event.json?search=device.generic_name:"trocar"&count=product_problems
```

Suggested device keyword list for pulling surgical items: `stapler`, `trocar`, `electrosurgical`, `clip applier`, `scissors`, `forceps`, `retractor`, `suture`, `surgical drape`, `surgical gown`, `insufflator`, `electrosurgical generator`, `surgical light`, `operating table`, `tourniquet`, `suction`. To get product codes, use `device/classification` with `medical_specialty_description:"General, Plastic Surgery"` (and other surgical specialties) rather than hard-coding them.

> Note: the research container could not reach `api.fda.gov` directly (sandbox network policy), so the queries above follow the documented syntax but were not executed. The **build/data agent must run a smoke test** (`limit=1`) first.

### Known data-quality issues and handling

| Issue | Handling |
|---|---|
| Many narratives are ALL CAPS | Keep `text_raw`. Make `text_norm` (sentence-case) for spaCy. Lowercase for NLTK stats. |
| Boilerplate ("IT WAS REPORTED THAT…", "DEVICE NOT RETURNED…") | Regex/Matcher strip list. Report how many sentences were removed. |
| Redaction tokens `(b)(4)` (trade secret) and `(b)(6)` (privacy) | Remove before analysis |
| Duplicate reports (same event, several reporters) | Deduplicate on normalized text hash |
| Skewed by manufacturer volume | MDR counts **cannot** be used as failure *rates* (FDA's own caveat). Dashboard must say "share of reports", never "failure rate". |
| Not staff voice, few positive comments | That's why synthetic data is added. Report results **per source** as well as combined. |

## 2. Gazetteer sources (also openFDA, CC0)

- `device/classification`: `device_name`, `product_code`, `medical_specialty_description`. Filter to surgical specialties and harvest generic instrument/equipment names for `PhraseMatcher`.
- `device/510k`: `applicant` and `device_name`. Gives manufacturer name variants (Inc., LLC, Corp.) to normalize.
- `device/recall` (optional): `reason_for_recall`, `product_description`. A short real-text panel ("Recent recalls mentioning staplers").

Build script: download → normalize names (lowercase, strip corporate suffixes) → deduplicate → write `data/patterns/or_patterns.jsonl` (spaCy) and `data/patterns/or_gazetteer.json` (NLTK MWETokenizer / browser).

## 3. Synthetic OR staff feedback

### Why and how

Real staff-voice feedback is private. We generate a **reproducible** synthetic set using **template + slot filling + controlled noise** in Python with a fixed random seed. Optionally, a second batch can be written by an LLM and human-reviewed. Templates are preferred as the core: they are reproducible, the ground-truth labels are known, and they are easy to explain.

### Record schema (`data/synthetic/feedback.jsonl`)

```json
{
  "id": "SYN-000123",
  "source": "synthetic",
  "is_synthetic": true,
  "date": "2025-03-14",
  "role": "scrub_tech",
  "service_line": "general_surgery",
  "procedure_type": "laparoscopic cholecystectomy",
  "category": "instrument",
  "item": "laparoscopic grasper",
  "item_id": "lap_grasper",
  "manufacturer": "Kestrel MedTech",
  "rating": 2,
  "text": "Kestrel graspers keep slipping on the gallbladder, jaws feel loose. Had to open a second set in OR 6.",
  "gold_sentiment": "negative",
  "gold_issue": ["slip", "loose"]
}
```

Field vocabularies:
- **role:** circulating_rn, scrub_tech, surgeon, surgical_resident, anesthesia, sterile_processing_tech, materials_manager, or_charge_nurse
- **service_line:** general_surgery, orthopedics, cardiac, neurosurgery, ob_gyn, urology, ent, plastics, vascular
- **category:** instrument, supply, equipment, workflow
- **rating:** 1–5. Generate it from the template's intended polarity, with noise, so ratings correlate with sentiment but not perfectly (realistic).

### Generation recipe

```python
import random, json, datetime
rng = random.Random(42)                                   # reproducible

ITEMS = {  # category -> [(item_text, item_id)]
  "instrument": [("Metzenbaum scissors", "metzenbaum_scissors"), ("linear stapler", "stapler"),
                 ("needle driver", "needle_driver"), ("Kelly clamp", "kelly_clamp"),
                 ("laparoscopic grasper", "lap_grasper"), ("Bovie pencil", "esu_pencil")],
  "supply":     [("staple reloads", "staple_cartridge"), ("lap sponges", "lap_sponge"),
                 ("surgical gowns", "gown"), ("grounding pads", "grounding_pad"), ("drapes", "drape")],
  "equipment":  [("C-arm", "c_arm"), ("insufflator", "insufflator"), ("OR table", "or_table"),
                 ("light source", "light_source"), ("ESU generator", "esu_generator")],
}
MAKERS = ["Northbeam Surgical", "Kestrel MedTech", "Halvorsen Instruments", "Bluepeak Supply Co."]  # fictional

NEG = ["The {item} from {maker} {issue} again during a {proc}.",
       "{maker} {item} are {adj_neg}. {extra_neg}",
       "Third time this week the {item} {issue}. Can we switch vendors?"]
POS = ["Really like the new {maker} {item}, {adj_pos} and {adj_pos2}.",
       "The {item} worked perfectly in {room}, big improvement over the old ones."]
MIXED = ["Love the {maker} {item} but the {item2} {issue}.",
         "{item} is {adj_pos}, though setup takes way too long."]
WORKFLOW = ["Tray for {proc} was missing the {item} so we waited {n} minutes for SPD.",
            "Turnover in {room} took {n} min because the {item} was back ordered."]
# slot pools: issue (jammed, misfired, tore at the seam, kept slipping, overheated...),
# adj_neg (dull, flimsy, cheap, hard to load), adj_pos (sharp, ergonomic, reliable),
# room ("OR 3".."OR 12"), proc (lap chole, total knee, CABG, C-section, TURP...), n (5..45)
```

**Noise and realism (apply with probability so the data isn't too clean):**
- Abbreviations and jargon: "lap chole", "TKA", "SPD", "Bovie", "pt", "OR 4", "ESU", "reloads"
- Negation and contrast: "not sharp at all", "didn't fire", "...but..."
- Intensity: ALL CAPS words, "!!!", "super", "extremely"
- Typos (1–3% of tokens: swap, drop or double a letter) to exercise NLTK `edit_distance`
- Length variety: 3-word gripes ("Bovie pad again!!") to 3-sentence reports
- Class balance target: ~50% negative, ~25% positive, ~25% neutral/mixed (feedback skews negative in reality)
- ~10% of comments with **no** gazetteer item (pure workflow) so entity recall isn't inflated

### Ethics and safety rules

1. **No PHI, ever:** no patient names, MRNs, dates of birth, ages tied to cases, or specific clinical outcomes. Refer to "the patient" or "pt" only generically, or not at all.
2. **No real people or facilities:** no staff names, no real hospital names. Rooms are "OR 1"–"OR 12".
3. **Fictional manufacturers for synthetic complaints.** Inventing negative feedback about real companies (e.g. "Medtronic staplers misfire") would create misleading claims about real products. Use clearly fictional names (the four above are examples; the data agent should do a quick web check that a chosen name is not a real device company). **Real manufacturer names appear only where they come from real FDA records.**
4. **Generic instrument names** (Kelly, Metzenbaum, Mayo, DeBakey: eponymous generic names) are fine. Avoid pairing **trademarked brand names** (Vicryl, LigaSure, Harmonic, Bair Hugger…) with synthetic complaints.
5. Every synthetic record carries `"is_synthetic": true`. The UI shows a "synthetic" badge and lets users filter by source.
6. The README / About page states: *"Synthetic data is for demonstration only and does not reflect any real product's performance. FDA MAUDE reports are unverified and cannot establish failure rates."*

## 4. Unified processed schema

Both sources map to one record format that the analysis pipeline consumes:

```json
{"id": "...", "source": "maude|synthetic", "is_synthetic": false, "date": "YYYY-MM-DD",
 "category": "instrument|supply|equipment|workflow|unknown", "item": "...", "manufacturer": "...",
 "role": null, "service_line": null, "rating": null,
 "text_raw": "...", "text_norm": "..."}
```

For MAUDE: `role`, `service_line` and `rating` are `null`. `category` comes from the gazetteer hit or the classification specialty. **Drop the `patient` array and any other non-device fields at ingest.**

## 5. Gold evaluation set

- Sample 150–200 records (stratified: about half MAUDE, half synthetic, all categories).
- Two team members label independently: sentence-level sentiment (pos/neu/neg) and entity spans (`INSTRUMENT`, `SUPPLY`, `EQUIPMENT`, `MANUFACTURER`). Report Cohen's κ (`nltk.metrics.agreement` or `sklearn`).
- Metrics: VADER stock vs. VADER + OR lexicon (accuracy, macro-F1); EntityRuler precision/recall/F1 per label; optionally, MAUDE `product_problems` vs. our extracted `ISSUE` lemmas.

## Sources

- openFDA Device Adverse Event API: https://open.fda.gov/apis/device/event/
- openFDA query parameters (limit 1000, skip 25000): https://open.fda.gov/apis/query-parameters/
- openFDA authentication and rate limits: https://open.fda.gov/apis/authentication/
- openFDA license (CC0 1.0): https://open.fda.gov/license/
- openFDA bulk downloads: https://open.fda.gov/data/downloads/
- FDA, About the MAUDE database (redaction under 21 CFR 803.9, AEMS transition, data caveats): https://www.fda.gov/medical-devices/mandatory-reporting-requirements-manufacturers-importers-and-device-user-facilities/manufacturer-and-user-facility-device-experience-database-maude
- FDA MDR data files: https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files
- openFDA device classification: https://open.fda.gov/apis/device/classification/
- openFDA device recall: https://open.fda.gov/apis/device/recall/
