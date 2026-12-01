# 04 — Netlify Functions and Edge Functions: languages and limits

Sources:
- https://docs.netlify.com/build/functions/configuration.md
- https://docs.netlify.com/build/functions/api.md
- https://docs.netlify.com/build/functions/background-functions.md
- https://docs.netlify.com/build/functions/overview.md
- https://docs.netlify.com/build/edge-functions/overview.md
- https://docs.netlify.com/build/edge-functions/limits.md
- https://docs.netlify.com/build/configure-builds/file-based-configuration.md (Functions section)

Retrieved: 2026-12-01

## Languages
- Functions configuration page offers language tabs for **TypeScript, JavaScript, Go** only.
- **Python functions are not supported per the docs**: no Functions page read mentions Python (configuration page checked explicitly: "The page does not mention Python"). There is no Python runtime option.
- Go functions are compiled with the build's Go version (manage-dependencies page).
- Edge Functions: "Using TypeScript and JavaScript ... All this dynamic processing happens in a secure runtime based on Deno".
- Default functions directory: `YOUR_BASE_DIRECTORY/netlify/functions` (`[functions] directory` to change).

## Serverless function defaults (configuration page table)
| Setting | Default | Configurable? |
|---|---|---|
| Region | `cmh` (US East, Ohio) | Yes |
| Memory | 1024 MB | Yes (Memory or vCPU) |
| Synchronous execution limit | 60 seconds | No |
| Scheduled execution limit | 30 seconds | No |
| Background execution limit | 15 minutes | No |
| Buffered request/response payload | 6 MB | No |
| Streamed response payload | 20 MB | No |
| Background request/response payload | 256 KB | No |

- Binary payloads: "Base64-encoded, which adds approximately 30% overhead - effectively reducing the binary request payload size limit to 4.5 MB."
- Memory: "Allowed range: 1024 to 4096 MB"; or `vcpu` 0.5 to 2.0 (0.5 = 1024 MB, 2.0 = 4096 MB). Available "on Credit-based Pro and Enterprise plans only". Billing "scales linearly with the configured size".
- API page: "Streaming functions have a 60-second execution limit and a 20 MB response size limit."
- Node runtime follows the build's Node version if it is a valid, non-soon-deprecated AWS Lambda runtime, else fallback Node.js 24; override with `AWS_LAMBDA_JS_RUNTIME` via UI/CLI/API (not netlify.toml).

## Background functions
- Enabled with `config.background = true` (legacy: `-background` filename suffix).
- Client gets "initial `202` success response"; work continues up to "the 15 minute execution limit".
- Retries: "If function invocation returns an error, a retry happens after one minute. If it fails again, another retry happens two minutes later."
- Available on credit-based plans "including Free, Personal, and Pro" and Enterprise.

## Edge Functions limits
- Code size: 20 MB after compression.
- Memory per set of deployed edge functions: 512 MB.
- CPU execution time per request: 50 ms (excludes waiting on I/O).
- Response header timeout: 40 s.
- Custom headers (incl. basic auth headers) "will not apply to edge functions".
- Can only rewrite to same-site URLs; use `fetch` for external.

## Headers/caching interplay
- Custom headers from `_headers`/`netlify.toml` do not apply to function responses; functions must set their own headers (headers page).
- Function responses are not cached by default (caching overview).

## Gotchas
- Netlify env vars defined only in `netlify.toml` are not available to functions at runtime; use UI/CLI/API.
- The 60 s sync limit is not configurable; heavy NLP per request is a poor fit even in JS.
- Wrapping Python via a JS function that shells out is not a documented/supported path; do not attempt.

## Applying this in OR Insight
- No Functions needed: all NLTK/spaCy work happens at build time; live analysis is Pyodide in the browser.
- Do not create `netlify/functions/`; if a scaffold appears, delete it to avoid accidental bundling.
- If a utility function is ever required (e.g. openFDA key proxy), it must be TS/JS, stay under 60 s / 6 MB, and read the key from a UI-scoped env var.
- Cite this note when asked "why not a Python API on Netlify": Functions languages are TS/JS/Go only.
