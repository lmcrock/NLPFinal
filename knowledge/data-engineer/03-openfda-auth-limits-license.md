# 03 — openFDA authentication, rate limits, license, terms

Sources:
- https://open.fda.gov/apis/authentication/
- https://open.fda.gov/license/
- https://open.fda.gov/terms/
- https://open.fda.gov/apis/device/event/ (disclaimer)
- https://open.fda.gov/apis/device/event/how-to-use-the-endpoint/

Retrieved: 2026-12-01

## API key and limits (authentication page)
- Rate limits (quote):
  - "**With no API key:** 240 requests per minute, per IP address. 1,000 requests per day, per IP address."
  - "**With an API key:** 240 requests per minute, per key. 120,000 requests per day, per key."
- For higher usage: "please contact us" (open@fda.hhs.gov). "Signing up for an API key means you agree to our terms of service."
- How to pass the key:
  - Query param, placed first: `https://api.fda.gov/drug/event.json?api_key=yourAPIKeyHere&search=...`
  - Or as a basic-auth username: `Authorization: Basic eW91ckFQSUtleUhlcmU6` (base64 of `key:`).
- "openFDA requires you to use `https://api.fda.gov` for all queries".
- **Inconsistency to note:** the authentication page now opens with "An API key is required to make calls to the openFDA API. The key is free of charge.", yet it still lists no-key limits. The device how-to page says "While you don't need an API Key to try or use the API, we recommend you get one if you are planning to use the API on a regular basis." Treat the key as **required in practice**: get one and store it as a secret.

## License (license page, last modified May 27, 2014)
- "unless otherwise noted, the content, data, documentation, code, and related materials on openFDA is public domain and made available with a Creative Commons CC0 1.0 Universal dedication."
- "You can copy, modify, distribute and perform the work, even for commercial purposes, all without asking permission."
- CC0 considerations: patent and trademark rights are not affected, and neither are "rights that other persons may have in the work or in how the work is used, such as publicity or privacy rights". No warranties. "When using or citing the work, you should not imply endorsement".
- **GMDN exception:** GMDN® content on openFDA is used under licence from The GMDN Agency. Anyone using it "as a basis for creating and supporting commercial services such as alternative categorization ... mapping to other categorizations or ontologies, or for AI training purposes, must first obtain an appropriate license". (GMDN terms appear in the UDI endpoint, not in device/event, classification or 510k fields.)

## Terms of service (terms page)
- The data is "generally unrestricted"; the *service* is subject to the terms.
- "Some data on openFDA may not be public domain ... Works where CC0 do not apply will be clearly marked by a warning".
- Attribution is not required but requested. Example citation: **"Data provided by the U.S. Food and Drug Administration (https://open.fda.gov)"**.
- Right to limit: if FDA believes you "attempted to exceed or circumvent these limits, your ability to use openFDA may be temporarily or permanently restricted."
- Service is "as is"; no warranty that data "will be error free".

## Disclaimer (device event page; also returned in `meta.disclaimer`)
- "Although MDRs are a valuable source of information, this passive surveillance system has limitations, including the potential submission of incomplete, inaccurate, untimely, unverified, or biased data. In addition, the incidence or prevalence of an event cannot be determined from this reporting system alone due to potential under-reporting of events and lack of information about frequency of device use."

## Gotchas
- 1,000/day without a key is easy to exceed during development. Re-runs plus pagination add up quickly.
- Never commit the key. Read it from an env var (e.g. `OPENFDA_API_KEY`) and keep it out of logs and URLs saved to provenance files (strip `api_key=`).
- 240/min applies with or without a key. Throttle to, e.g., ≤ 3 req/s.
- Do not use GMDN term names from the UDI endpoint as gazetteer or training data (licence restriction).

## Applying this in OR Insight
- Get a free key. Load it from `OPENFDA_API_KEY`, and fall back to keyless mode with a warning about the 1,000/day cap.
- Put the openFDA citation line and the CC0 note in README / About, alongside the MAUDE disclaimer.
- Cache every raw response (`data/raw/openfda/...json`) so that re-runs don't hit the API again.
- Use only device/event, classification and 510k fields. Skip the UDI GMDN fields.
