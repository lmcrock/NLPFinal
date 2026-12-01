# 02 — openFDA query syntax, parameters and paging

Sources:
- https://open.fda.gov/apis/query-syntax/
- https://open.fda.gov/apis/query-parameters/
- https://open.fda.gov/apis/advanced-syntax/
- https://open.fda.gov/apis/dates-and-ranges/
- https://open.fda.gov/apis/missing-values/
- https://open.fda.gov/apis/wildcard-search/
- https://open.fda.gov/apis/paging/
- https://open.fda.gov/apis/anatomy-of-a-response/
- https://open.fda.gov/apis/device/event/example-api-queries/

Retrieved: 2026-12-01

## Basics (query-syntax)
- Parameters are joined by `&`. Searches use `search=field:term`: "there is only one equals sign `=` and there is a colon `:` between the field to search, and the term".
- Documented patterns:
  - `search=field:term`: search one field.
  - `search=field:term+AND+field:term`: match **both**.
  - `search=field:term+field:term`: match **either** (a bare `+`, meaning a space, acts as OR).
  - `sort=report_date:desc`: sort.
  - `search=field:term&count=another_field`: count unique values within the matched set.

## Parameters (query-parameters)
| Param | Meaning |
|---|---|
| `search` | "What to search for, in which fields. If you don't specify a field to search, the API will search in every field." |
| `sort` | Sort by field with `:asc` / `:desc` |
| `count` | "Count the number of unique values of a certain field ... By default, the API returns the 1000 most frequent values." |
| `limit` | "the largest allowed value for the `limit` parameter is 1000." Default = 1 record. |
| `skip` | "Skip this number of records ... Use in combination with `limit` to paginate results." Max **25000**. |
| `api_key` | see 03 |
| `search_after` | see Paging (not on the parameters page; it appears in the `Link` header URL) |

## Advanced syntax
- Spaces: "Queries use the plus sign `+` in place of the space character."
- Phrases: double quotes, e.g. `"multiple+myeloma"`.
- Grouping: `patient.drug.medicinalproduct:(cetirizine+OR+loratadine+OR+diphenhydramine)`
- AND: `(field:(a+OR+b+OR+c))+AND+serious:2`.
- NOT: **not documented on the pages read.** It is a Lucene-style backend (Elasticsearch is referenced on the paging page), so `NOT` / `-` may work. **Unverified**: test before relying on it.

## Ranges and dates
- "Specify an *inclusive* range by using square brackets `[min+TO+max]`." Example: `[1+TO+5]`.
- Documented date example: `[2004-01-01+TO+2005-01-01]`.
- docs/03 uses `YYYYMMDD` (`[20240101+TO+20251231]`). This is widely used but **not shown in the docs pages read, so it is unverified**. Prefer the documented `YYYY-MM-DD` form, or smoke-test both.

## Missing values
- `_missing_:field`: field has no value. `_exists_:field`: field has a value. (The examples on the page use `drug/event` `companynumb`; the syntax form is the standard `search=_missing_:companynumb`.)

## Wildcards
- Only `*` ("matches zero or more characters"). "This feature is available on all API Endpoints."
- On a regular field the match is case-insensitive and token-level (e.g. `child*`). On a `.exact` field "the entire field value must match the pattern in a case-sensitive fashion" (e.g. `brand_name.exact:*Night*Cough*Max*`).

## .exact and count
- Count a whole phrase with `.exact`, e.g. `count=event_type.exact`. Without it each word is counted separately.
- Only fields with `is_exact: true` in the YAML have `.exact` (see 01). `count` returns at most 1000 terms.

## Paging (paging page)
- Quote: "Using combinations of the `skip`/`limit` parameters you can page through a result set that has up to `26,000` hits." That is skip ≤ 25000 plus limit ≤ 1000.
- For bigger result sets there are two options:
  1. **Downloads** (see 04).
  2. **search_after**. Run the first query WITHOUT `skip` ("`skip` and `search_after` do not work together"). The documented example includes a `sort`. Then read the HTTP `Link` header, `rel="next"`, follow that URL, and repeat until no `Link` header is returned ("Missing header indicates you are already on the last page").
  - Example Link value: `<https://api.fda.gov/drug/event.json?search=...&limit=100&sort=receivedate%3Aasc&skip=0&search_after=0%3D1068076800000%3B1%3Dsafetyreport%25234022687>; rel="next"`

## Error responses
- **Not documented on any page read** (query pages, anatomy-of-a-response, /apis/). **Unverified, from general knowledge:** a no-hit search returns HTTP 404 with JSON like `{"error":{"code":"NOT_FOUND","message":"No matches found!"}}`, a malformed query returns 400 / `BAD_REQUEST`, and exceeding rate limits returns HTTP 429. Code defensively: treat 404 as "zero results", retry 429/5xx with backoff, and fail loudly on 400.

## Gotchas
- URL-encode quotes (`%22`) and spaces (`+` or `%20`) carefully. In Python `requests`, pass the search string so that `+` is not double-encoded. Build the URL manually or use `params` with `safe` handling, and test.
- Bare `+` between clauses means OR, not AND. Always write `+AND+` explicitly.
- `skip` beyond 25000 fails, and you cannot combine `skip` with `search_after`.
- `meta.results.total` can change between pages because of weekly updates. Use a fixed date range per pull.
- `count` output has no `meta.results` paging, and is capped at 1000 terms.

## Applying this in OR Insight
- Pull per device keyword AND a date window small enough to stay under 26,000 hits, e.g. `device.generic_name:stapler+AND+event_type:Malfunction+AND+date_received:[2024-01-01+TO+2024-06-30]`, with `limit=1000`.
- For counts in the dashboard (top manufacturers, top problems), use `count=device.manufacturer_d_name.exact` rather than downloading everything.
- If a window exceeds 26k hits, split the date range. Use `search_after` only if splitting is awkward.
- The fetch script must handle 404-as-empty and 429 backoff, and it must record the exact URL and `meta.last_updated` in a provenance log.
