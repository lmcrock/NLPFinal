# Honest data display: FDA MAUDE caveats, sample sizes, uncertainty

Sources:
- https://www.fda.gov/medical-devices/mandatory-reporting-requirements-manufacturers-importers-and-device-user-facilities/about-manufacturer-and-user-facility-device-experience-maude-database
  (redirected from .../manufacturer-and-user-facility-device-experience-database-maude; page modified 2025-12-08)

Retrieved: 2026-12-01

## What MAUDE is (FDA)

- "The Manufacturer and User Facility Device Experience (MAUDE) database contains medical device reports (MDRs) of adverse events."
- It "Contains the last ten years of MDR data" and is "updated every month to include reports received through the last day of the previous month."
- Redactions: trade secrets become "(b)(4)" and personal or medical information becomes "(b)(6)", under FOIA exemptions.
- Follow-up reports: "FDA displays the most recent MDR information in MAUDE". A report can change after a snapshot is taken.

## The limitations that constrain chart labels (verbatim)

> "MDR data is not intended to be used either to evaluate rates of adverse events, evaluate a change in event rates over
> time, or to compare adverse event occurrence rates across devices."

> "The submission of an MDR itself does not necessarily demonstrate that the device caused or contributed to the adverse
> outcome or event."

> "The incidence, prevalence, or cause of an event cannot be determined from this reporting system alone due to
> under-reporting of events, inaccuracies in reports, lack of verification that the device caused the reported event,
> and lack of information about frequency of device use."

> "MDRs comprise only one of the FDA's several important postmarket surveillance data sources."

21 CFR 803.16 disclaimer (quoted on the page): a report "does not necessarily reflect a conclusion by the party submitting the
report or by FDA that the report … constitutes an admission that the device … caused or contributed to the reportable event."

## What this means for charts

| Do not | Do |
|---|---|
| "Failure rate", "defect rate", "incidence", "risk" | "Share of reports", "number of reports", "reports mentioning X" |
| Rank manufacturers or devices as safer or less safe | "Among reports in this sample, X appears in N reports (P% of reports)" |
| Trend line titled "failures over time" | "Reports received per month (reporting volume, not event rate)" |
| Imply causation ("stapler caused…") | "Reports describing…" / "narratives mentioning…" |

- There is no denominator (device usage), so any proportion must be **within reports** (share of reports), never per device used.
  FDA's words: "lack of information about frequency of device use".
- A comparison between manufacturers reflects reporting volume and market share, not quality. Every manufacturer chart needs that caveat next to it.
- Time trends show reporting behavior, not event rates. FDA explicitly excludes "a change in event rates over time".

## Sample sizes and uncertainty (project conventions; not from FDA)

These are standard statistical practice adopted for this project. They are **not quoted from an official source in this note**.

- Show `n` next to every aggregate: in the label (`Stapler (n=310)`), the tooltip and the data table.
- Suppress or grey out groups with small n, e.g. n < 10 (the threshold is a project choice). Mean compound over 3 reports is noise.
- Mean VADER compound: show the spread or uncertainty if you can, such as the standard deviation or a 95% CI from the pipeline.
  Chart.js has no built-in error bars. Use a plugin, or show the CI as text in the tooltip and table (plugin options **not verified**).
- A share of reports for a category: if you show an interval, compute it at build time (e.g. Wilson) and put it in the JSON. Do not compute it in the browser.
- Sentiment of synthetic feedback reflects the templates the team wrote. Label it as such, and never pool it with MAUDE in one statistic.

## Gotchas

- MAUDE text is written in a negative, incident-report style. Negative VADER scores show the genre, not that the product is bad.
  Say this near the sentiment charts.
- The snapshot date matters, because MAUDE is updated monthly and follow-ups overwrite older records. Show "MAUDE snapshot: YYYY-MM-DD".
- A word like "death" in a narrative does not make it a death report (FDA example). Do not chart keyword hits as outcomes.

## Applying this in OR Insight

- Axis titles, tooltips and captions say "share of reports" or "number of reports", never "failure rate". Add a lint or grep check in QA.
- Each MAUDE chart carries a one-line caveat that links to the About page and quotes "not intended to be used … to evaluate rates of adverse events".
- Real and synthetic data are always in separate datasets or panels, with "FDA MAUDE (real)" and "Synthetic" labels and a synthetic badge.
- Every bar label or tooltip includes `n`. Groups below the minimum n are hidden or marked "insufficient data".
- The footer shows the snapshot date and the record counts per source.
