# pytest basics for OR Insight

Sources:
- https://docs.pytest.org/en/stable/getting-started.html
- https://docs.pytest.org/en/stable/how-to/fixtures.html
- https://docs.pytest.org/en/stable/how-to/parametrize.html
- https://docs.pytest.org/en/stable/how-to/skipping.html
- https://docs.pytest.org/en/stable/how-to/mark.html
- https://docs.pytest.org/en/stable/how-to/assert.html
- https://docs.pytest.org/en/stable/how-to/usage.html (fetched, but the extractor returned nothing useful; CLI flags below were checked with `pytest --help` on pytest 9.1.1 instead)

Retrieved: 2026-12-01 (docs show pytest 9.2.0; checked locally on pytest 9.1.1 with spaCy 3.8.18)

## Install and discovery
- `pip install -U pytest`. Docs say to install into a virtual environment, not the OS Python.
- Docs: "`pytest` will run all files of the form `test_*.py` or `*_test.py` in the current directory and its subdirectories."
- Test functions start with `test_`. Classes must start with `Test` ("otherwise the class will be skipped"). They need no base class. Each test gets "a unique instance of the class".
- `pytest --fixtures` lists builtin and custom fixtures. Add `-v` to include fixtures whose names start with `_`.

## Plain `assert` and assertion rewriting
- Use a bare `assert`. On failure pytest reports the intermediate values (for example `assert 4 == 5` / `+ where 4 = func(3)`).
- How it works: "rewriting assert statements before they are run ... pytest only rewrites test modules directly discovered by its test collection process, so asserts in supporting modules which are not themselves test modules will not be rewritten." To rewrite a helper module, call `pytest.register_assert_rewrite(...)` before importing it (the docs suggest the root `conftest.py`).
- Turn rewriting off with `PYTEST_DONT_REWRITE` in a module docstring, or with `--assert=plain`.
- Exceptions: `with pytest.raises(ValueError, match=r".* 123 .*"):`. `match` is a regex applied to `str(exception)`.
- Floats: `assert (0.1 + 0.2) == pytest.approx(0.3)`. It works with scalars, lists and NumPy arrays.

## Fixtures
- Request a fixture by naming it as a test argument. Fixtures can depend on other fixtures.
- Scopes (verbatim): `function` "the default scope, the fixture is destroyed at the end of the test"; `class`; `module`; `package`; `session` "the fixture is destroyed at the end of the test session."
- Teardown: put cleanup code after a `yield` in the fixture.
- `conftest.py`: put fixtures here "so that tests from multiple test modules in the directory can access the fixture function". Tests use them without importing.
- `@pytest.fixture(autouse=True)` applies the fixture to every test that can see it. `scope=` can also be a callable `(fixture_name, config) -> str` (dynamic scope).
- Builtin `tmp_path` fixture: "Before the test runs, pytest creates a unique-per-test-invocation temporary directory". It is a `pathlib.Path`.

Load spaCy once per run (checked locally: the fixture body ran once across 4 tests):
```python
# tests/conftest.py
import pytest, spacy

@pytest.fixture(scope="session")
def nlp():
    return spacy.load("en_core_web_sm")   # or build the OR pipeline from pipeline/spacy_stage.py
```

## Parametrize
```python
@pytest.mark.parametrize("test_input,expected", [("3+5", 8), ("2+4", 6),
    pytest.param("6*9", 42, marks=pytest.mark.xfail)])
def test_eval(test_input, expected): ...
```
- `ids=[...]` names each case, for example `test_ruler[caps]`. This was checked locally.
- Stacked `@pytest.mark.parametrize` decorators run every combination of the values.
- Docs note: "Parameter values are passed as-is to tests (no copy whatsoever)". If a test mutates a list or dict parameter, later cases see the change.
- If the parameter list is empty, the `empty_parameter_set_mark` ini option decides what happens.

## Markers: skip, skipif, xfail, custom
- `@pytest.mark.skip(reason=...)`. `pytest.skip("msg")` skips imperatively.
- `@pytest.mark.skipif(cond, reason=...)`.
- `mod = pytest.importorskip("docutils", minversion="0.3")` skips the test if the import fails.
- `@pytest.mark.xfail(condition, *, reason=, raises=, run=True, strict=False)`.
  - With `raises=`, a failure from any other exception counts as a real failure.
  - With `run=False`, the test is not executed.
  - With `strict=True`, an XPASS fails the suite. The default is non-strict: "Both XFAIL and XPASS don't fail the test suite by default."
- The ini option is `strict_xfail`, with alias `xfail_strict` (from `pytest --help` on 9.1.1). Its default is False.
- Register custom markers in config to avoid the "unregistered mark" warning:
  ```ini
  [pytest]
  markers =
      slow: marks tests as slow (deselect with '-m "not slow"')
      e2e: Playwright tests against a deployed URL
  strict_markers = true    # or addopts = --strict-markers ; unknown marks become errors
  ```

## Command line (checked with `pytest --help`)
- `-q` / `--quiet`: less output.
- `-x` / `--exitfirst`: stop at the first failure. `--maxfail=N` stops after N failures.
- `-k EXPRESSION`: substring or boolean expression, for example `-k "caps or plural"` (checked locally).
- `-m MARKEXPR`: select by marker, for example `-m "not e2e"`.
- `-rxXs`: show extra summary lines for xfailed, xpassed and skipped tests.
- Node ids: `pytest tests/test_nltk.py::test_negation`.

## Gotchas
- `python -m pytest` and plain `pytest` differ in `sys.path`. With `python -m`, the current directory is on `sys.path`, so `import pipeline` works. *Unverified here: the usage page could not be extracted. This is standard Python `-m` behaviour.*
- Session fixtures are shared state. Never mutate the shared `nlp`, for example by adding patterns inside a test. Build a separate function-scoped pipeline for that.
- A non-strict xfail that starts passing is easy to miss. Use `strict=True` for "known bug" cases so the team sees when a bug is fixed.
- Asserts in helper modules such as `tests/helpers.py` are not rewritten unless registered.

## Applying this in OR Insight
- `tests/conftest.py`: put session-scoped `nlp` (spaCy and EntityRuler) and `sia` (VADER with the OR lexicon) fixtures here, plus a `gold` fixture that loads `data/gold/gold_labels.jsonl`.
- Use `@pytest.mark.parametrize` with readable `ids` for the must-have cases: "OR 4" vs "or", "did not fire", ALL CAPS, "scissors", "...but...".
- Use `tmp_path` to run the pipeline on a 3-record fixture file and check that the JSON contract keys exist.
- Register an `e2e` marker. CI or the build runs `pytest -m "not e2e" -q`, and the Deploy Preview check runs `-m e2e`.
- Mark known lexicon gaps `xfail(strict=True, reason=...)` instead of deleting the tests.
