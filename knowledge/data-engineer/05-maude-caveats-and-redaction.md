# 05 — MAUDE caveats, redaction (21 CFR 803.9), (b)(4)/(b)(6), AEMS transition

Sources:
- https://www.fda.gov/medical-devices/mandatory-reporting-requirements-manufacturers-importers-and-device-user-facilities/manufacturer-and-user-facility-device-experience-database-maude (redirects to .../about-manufacturer-and-user-facility-device-experience-maude-database; page modified 12/08/2025)
- https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-803/subpart-A/section-803.9 (eCFR, up to date as of 11/27/2026; no changes since 1/03/2017)
- https://www.fda.gov/news-events/press-announcements/fda-launches-new-adverse-event-look-tool (March 11, 2026)
- https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files (search-result excerpt only; full scrape timed out)
- https://open.fda.gov/apis/device/event/

Retrieved: 2026-12-01

## MAUDE web database (FDA "About MAUDE")
- The MAUDE search UI "Contains the last ten years of MDR data" and is "updated every month". Older reports and some 803.19-exemption reports are on the MDR Data Files page. (openFDA is a separate, weekly-updated copy.)
- **Limitations (quote):** "MDR data is not intended to be used either to evaluate rates of adverse events, evaluate a change in event rates over time, or to compare adverse event occurrence rates across devices."
- "The submission of an MDR itself does not necessarily demonstrate that the device caused or contributed to the adverse outcome or event."
- "The incidence, prevalence, or cause of an event cannot be determined from this reporting system alone due to under-reporting of events, inaccuracies in reports, lack of verification that the device caused the reported event, and lack of information about frequency of device use."
- 21 CFR 803.16 disclaimer: a report "does not necessarily reflect a conclusion ... that the report or information constitutes an admission that the device ... caused or contributed to the reportable event."
- Follow-ups: "FDA displays the most recent MDR information in MAUDE". Narrative fields accumulate text from follow-up reports ("Any additional information provided in follow-up reports is added to previously provided manufacturer narratives").
- 803.22(b)(2) forwarded reports carry the boilerplate: "This report reflects information received by FDA in the form of a notification per 803.22(b)(2)."
- RWD exemption reports are tagged `RWDYYXXXXX`. Summary reports (`Summary Report (Y/N)`, "Number of Events Summarized") can describe many events in one MDR.

## Redaction tokens (quote)
- "If a report contains trade secret or confidential business information, that text is replaced by "(b)(4)". If a report contains personal or medical files information, that text is replaced by "(b)(6)"." These refer to FOIA exemptions. Example: "(b)(6)" may replace "a patient's date of birth".
- **NOT redacted:** "Certain patient demographic details such as age, sex, weight, race, and ethnicity provided in MDRs are not redacted, provided that the disclosure ... does not infringe upon the confidentiality of personal identifying information."
- Narrative fields "Event or Problem Description" and "Additional Manufacturer Narrative" are "redacted in accordance with 21 CFR 803.9". User facility ID numbers inside report numbers are redacted. UDI-Public has serial-number-type PIs redacted.

## 21 CFR 803.9: what FDA deletes before public disclosure (verbatim)
- (b) "Before we disclose a report to the public, we will delete the following:
  (1) Any information that constitutes trade secret or confidential commercial or financial information under § 20.61 of this chapter;
  (2) Any personal, medical, and similar information, including the serial number of implanted devices, which would constitute an invasion of personal privacy under § 20.63 of this chapter ...; and
  (3) Any names and other identifying information of a third party that voluntarily submitted an adverse event report."
- (c) "We may not disclose the identity of a device user facility that makes a report under this part" (except for enforcement, manufacturer communications, HHS/DOJ/Congress).

## AEMS transition
- FDA press release (Mar 11, 2026) launched the **Adverse Event Monitoring System (AEMS)**. Quote: "By the end of May 2026, AEMS will contain real-time adverse event reports for all FDA-regulated products, consistent with meeting agency obligations not to release individually identifiable patient or consumer information." MAUDE is listed among the legacy systems to be replaced. FDA also plans to "roll out enhanced application program interfaces (APIs)".
- The MDR Data Files page (search excerpt) says: "In 2026, the data in the MAUDE Database will become available in the FDA's Adverse Event Monitoring System (AEMS)."
- Yet as of 2026-12-01 the openFDA device/event Key Facts still show weekly updates, with data through 2026-11-25. So openFDA still serves MAUDE-format records.
- **Unverified:** whether openFDA device/event is now fed from AEMS, and whether any field semantics changed. Third-party sites claim the migration completed by end of May 2026, but no FDA page read confirms it.

## Gotchas
- Redaction is FDA's job but it is not a PHI guarantee for us. Narratives may still contain ages, sexes, clinical course, and possibly free-text dates or places. Run our own PHI scrub (see 07).
- `(b)(4)` / `(b)(6)` tokens break tokenization and sentiment. Replace them with a neutral placeholder or remove them, and count how many were removed.
- Follow-up text is concatenated, so duplicate sentences inside one record are common. De-duplicate at the sentence level as well as the record level.
- Report counts reflect reporting behaviour (volume, mandatory vs voluntary, summary reports), not failure frequency.

## Applying this in OR Insight
- The dashboard copy must say "share of reports" / "number of reports", never "failure rate" or "more dangerous". Quote FDA's "not intended to be used ... to evaluate rates" line on the About page.
- Ingest step: regex `\(b\)\s*\(\s*[46]\s*\)` → strip. Log the counts per record. Also strip the 803.22(b)(2) boilerplate sentence.
- Drop `patient[]` and keep only device and narrative fields. Then run the 07 PHI checks on `text_raw`, and quarantine any hits instead of silently publishing them.
- Exclude or flag summary reports (`Number of Events Summarized` > 1) if that field is present, so one MDR doesn't count as many.
- Add a README note: "MAUDE moved into FDA AEMS in 2026. If openFDA device/event changes, check AEMS APIs."
