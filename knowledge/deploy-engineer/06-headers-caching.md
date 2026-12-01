# 06 — Custom headers and caching for static assets

Sources:
- https://docs.netlify.com/manage/routing/headers.md
- https://docs.netlify.com/build/caching/caching-overview.md
- https://docs.netlify.com/build/configure-builds/file-based-configuration.md (Headers section)
- https://docs.netlify.com/build/configure-builds/troubleshooting-tips.md (Post processing)

Retrieved: 2026-12-01

## Two ways to set headers
1. `_headers` plain-text file in the **publish directory**.
2. `[[headers]]` tables in `netlify.toml` ("more structured configuration and additional capabilities", e.g. headers on proxy redirects).

`_headers` syntax:
```
# comment
/data/*
  Cache-Control: public, max-age=300
/*
  X-Frame-Options: DENY
```
netlify.toml syntax (keys `for`, `values`):
```toml
[[headers]]
  for = "/data/*"
  [headers.values]
    Cache-Control = "public, max-age=300"
```
- Header names are case insensitive.
- Paths: `*` wildcard anywhere in a segment; `:placeholder` only at segment start; not both in one segment.
- Multi-value: repeat the header in `_headers`, or use a `'''` multi-line string in TOML; Netlify collapses to `cache-control: max-age=0,no-cache,no-store,must-revalidate`.

## Limitations
- "Custom headers apply only to files Netlify serves from our own backing store." Not to proxied content, Functions, or Edge Functions.
- Headers (both methods) "are global for all builds and cannot be scoped for specific branches or deploy contexts". Workaround: keep per-context header files elsewhere and `cp` one to `<publish>/_headers` in each context's build command.
- Ignored/reserved headers include `Content-Encoding`, `Content-Length`, `Date`, `Location` (use redirects), `Server`, `Set-Cookie` (may be overridden), `Transfer-Encoding`, `Age`, `Accept-Ranges`.
- Unprocessable header rules are reported near the end of the build log / Deploy Summary and do not fail the deploy (check the log).
- Basic-Auth header: Pro/Enterprise; "Using basic-auth on any page of your website disables caching for the entire website."

## Default caching (static assets)
- "Static asset responses on Netlify are cached on Netlify's global edge nodes and automatically invalidated whenever a deploy changes the content."
- Defaults when you set nothing:
```
Netlify-CDN-Cache-Control: public, s-maxage=31536000, must-revalidate
Cache-Control: public, max-age=0, must-revalidate
```
- So browsers revalidate every request (max-age=0) while the CDN keeps assets up to a year; every new deploy invalidates the CDN cache for that deploy context.
- For static assets "we treat static asset responses as fresh for up to one year and ignore any attempts to set cache control headers with a shorter `max-age`" (this concerns Netlify's edge cache; custom `Cache-Control` is still sent downstream to browsers — "set caching headers that are sent downstream for static assets").
- Header precedence: `Netlify-CDN-Cache-Control` > `CDN-Cache-Control` > `Cache-Control`; `CDN-Cache-Control` and `Cache-Control` are passed downstream.
- Debug with the `Cache-Status` response header, e.g. `"Netlify Edge"; hit` or `fwd=miss`.

## Gotchas
- A long browser `max-age` on non-fingerprinted files (e.g. `/data/summary.json`) means visitors may see stale data after a redeploy, because the browser will not revalidate. Only use long `max-age`/`immutable` for versioned/hashed filenames (general HTTP practice, not a Netlify doc quote).
- `_headers` must end up in the publish dir (`site/`), not the repo root.
- If both `_headers` and `[[headers]]` exist, how conflicts merge is not specified on the pages read (unverified); use one method.

## Applying this in OR Insight
- Use `netlify.toml` `[[headers]]` only (single source of truth); no `_headers` file.
- `/data/*` JSON: short browser cache (`public, max-age=300`) or keep the default `max-age=0, must-revalidate` so new builds show immediately.
- `/nltk_data.zip`: moderate browser cache (e.g. `public, max-age=86400`) since it changes rarely; or fingerprint the filename and use `max-age=31536000, immutable`.
- Pyodide itself comes from jsDelivr with a pinned version, so its caching is not our headers' concern.
- Verify with `curl -sI https://<site>/data/summary.json | grep -i -E 'cache-control|cache-status'` after deploy.
