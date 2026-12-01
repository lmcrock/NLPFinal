# Playwright for Python (pytest-playwright) smoke tests

Sources:
- https://playwright.dev/python/docs/intro
- https://playwright.dev/python/docs/locators
- https://playwright.dev/python/docs/test-assertions
- https://playwright.dev/python/docs/test-runners
- https://playwright.dev/python/docs/api/class-page (page.goto options only)

Retrieved: 2026-12-01. Not run locally: no browser was installed in this sandbox, so everything below comes from the docs.

## Install and run
```bash
pip install pytest-playwright
playwright install            # downloads browsers; `playwright install chromium` for just one (unverified flag form)
pytest                        # headless chromium by default
```
- Intro page: "By default tests will be run on chromium ... Tests are run in headless mode meaning no browser UI will open up".
- Requires Python 3.8 or later.
- CLI options (from the test-runners page):
  - `--headed` (default: headless)
  - `--browser chromium|firefox|webkit` (repeatable; default chromium)
  - `--slowmo` (ms)
  - `--output` (default `test-results`)
  - `--tracing on|off|retain-on-failure`
  - `--video ...`
  - `--screenshot on|off|only-on-failure`
  - `--full-page-screenshot`
- Docs: "CLI arguments are only applied to the default `browser`, `context` and `page` fixtures."
- Default flags can go in `pytest.ini` with `addopts = ...`.

## Fixtures provided by the plugin
- Function scope: `page`, `context`, `new_context`.
- Session scope: `playwright`, `browser_type`, `browser`, `browser_name`, `browser_channel`, `is_chromium`/`is_webkit`/`is_firefox`.
- Override fixtures: `browser_context_args` (returns a dict for `browser.new_context()`), `browser_type_launch_args`, `connect_options`.
- Per-test override: `@pytest.mark.browser_context_args(...)`. Browser filtering: `@pytest.mark.skip_browser("firefox")` and `@pytest.mark.only_browser("chromium")`.

## Running against a deployed URL
- `pytest --base-url https://deploy-preview-12--site.netlify.app` (via the `pytest-base-url` plugin). After that, `page.goto("/")` resolves against the base URL.
- `page.goto(url, *, referer=None, timeout=None, wait_until=None)`:
  - `timeout`: "defaults to 30 seconds, pass `0` to disable timeout".
  - `wait_until` defaults to `"load"`. Other values: `"domcontentloaded"`, `"networkidle"`, `"commit"`.
  - `networkidle` is "**DISCOURAGED** ... Don't use this method for testing, rely on web assertions to assess readiness instead."
- `page.set_default_timeout(ms)` and `page.set_default_navigation_timeout(ms)` change the defaults.

## Locators (recommended built-ins)
- `page.get_by_role(role, name=..., exact=...)`, `get_by_text`, `get_by_label`, `get_by_placeholder`, `get_by_alt_text`, `get_by_title`, `get_by_test_id` (uses `data-testid` by default; change it with `playwright.selectors.set_test_id_attribute("data-pw")`).
- "Matching by text always normalizes whitespace, even with exact match."
- "Locators are strict": an action on a locator that matches more than one element throws. Narrow it with `.filter(has_text=...)` or chain locators.
- "Locators are the central piece of Playwright's auto-waiting and retry-ability."

## Assertions (`from playwright.sync_api import Page, expect`)
- "Playwright includes web-specific assertions that automatically retry until the expected condition is met."
- **Default assertion timeout: 5 seconds.** You can change it per call or globally:
  ```python
  expect(loc).to_be_visible(timeout=10_000)
  expect.set_options(timeout=10_000)
  expect(loc, "custom failure message").to_be_visible()
  ```
- Useful assertions:
  - Page: `to_have_title`, `to_have_url`.
  - Locator: `to_be_visible`, `to_be_hidden`, `to_be_enabled`, `to_be_disabled`, `to_have_text`, `to_contain_text`, `to_have_count`, `to_have_attribute`, `to_have_value`.
  - Response: `to_be_ok`.
- Negation uses `expect(x).not_to_be_visible()` etc. *Not on the extracted part of the page; this is the standard Python API naming (unverified here).*

## Smoke test sketch (waiting for a slow Pyodide load)
```python
import re
from playwright.sync_api import Page, expect

PYODIDE_READY_MS = 120_000   # Pyodide + nltk wheel + nltk_data.zip can take tens of seconds on cold cache

def test_dashboard_loads(page: Page):
    page.goto("/")
    expect(page).to_have_title(re.compile("OR Insight"))
    expect(page.get_by_role("heading", level=1)).to_be_visible()

def test_live_analyzer(page: Page):
    page.goto("/")
    box = page.get_by_label("Comment")                       # match the real label text
    analyze = page.get_by_role("button", name="Analyze")
    expect(analyze).to_be_enabled(timeout=PYODIDE_READY_MS)  # worker signals ready -> button enabled
    box.fill("The Kelly clamp did not close but the team was great.")
    analyze.click()
    expect(page.get_by_test_id("live-result")).to_contain_text("INSTRUMENT", timeout=30_000)
```
- Wait for an observable ready state, such as a button becoming enabled or a status text changing, using a long timeout on `expect`. Do not use `time.sleep` or `networkidle`.
- `get_by_role("heading", level=1)` uses a `level` option. *I did not see this option on the extracted locator page; check it against the API reference.*

## Gotchas
- The 5 s expect timeout and the 30 s goto timeout are both too short for a cold Pyodide start. Set explicit timeouts on the readiness check only.
- Strictness: `get_by_role("button")` throws when there are several buttons. Always pass `name=`.
- CLI flags do not reach contexts you create yourself with `browser.new_context()`.
- `playwright install` needs network access to download browsers. Netlify's build image may not allow it, so run the smoke test from CI or locally against the Deploy Preview URL.

## Applying this in OR Insight
- Put the tests in `tests/e2e/test_smoke.py` with `@pytest.mark.e2e`. Run them with `pytest -m e2e --base-url <deploy-preview-url>`.
- Ask the Frontend engineer to add stable hooks (`data-testid="live-result"`, `data-testid="pyodide-status"`) and an accessible label on the comment box.
- Static checks: the page title, that charts render (`to_have_count` > 0 on chart containers), the synthetic badge is visible, and the disclaimer link is present.
- Live box checks: wait up to about 120 s for ready, submit a must-have case, and check that the output matches the build-time output for the same text (the "live and build agree" case).
- Run with `--tracing retain-on-failure --screenshot only-on-failure` so failures leave artifacts.
