# P6: dev tools, ruff, mypy, `make check` (I-13)

Live doc: `docs/live/static-checks.md` (`affects: testing`, `issue: I-13`). It holds:
- the dev venv;
- `pyproject.toml`'s rules;
- `make check`;
- how to run the suites with the dev venv.

Its decision note is V446: the dev tools live in `~/Himinbjorg/devtools/`, apart from the base.

## P6.1 The dev venv (S; a download)
- **Acceptance:**
  1. **First,** with nothing fetched: `python -m pip install --dry-run --ignore-installed --report <scratchpad>/devtools.json ruff mypy pytest-xdist jsonschema` on the base's Python. Write each file's name, version, source URL and size into this step's log. A size is from the report's `download_info`, or from the index's `Content-Length` (`python -m pip download --no-deps --dry-run` does not exist, so read the report).
  2. **Then** make `~/Himinbjorg/devtools` with `python -m venv --system-site-packages`, and install those four into it, pinned to the versions logged.
  3. Write `recipes/devtools.txt`, the pins, so another machine makes the same venv; and `env/devtools.sh`, the three commands that make it.
- **No network:** if the dry run cannot reach the index, the step is `blocked`: write the error, and P6.2's jsonschema case and P7 are blocked with it. P6.3 still goes on with what it can.
- **Files:** `recipes/devtools.txt`, `env/devtools.sh` (new); `~/Himinbjorg/devtools/`, outside the repo.
- **Check:**
  - `~/Himinbjorg/devtools/bin/python -c "import yoda, jsonschema, xdist; print('ok')"`;
  - `~/Himinbjorg/devtools/bin/ruff --version`;
  - `~/Himinbjorg/devtools/bin/mypy --version`.
- **Blocked by:** P3.
- **Log:**

## P6.2 The jsonschema test runs (XS)
- **Acceptance:** `test_errand_file.py:274`'s test runs under the dev venv's Python and passes. Under the base's, it still skips, with its reason.
- **Check:** `~/Himinbjorg/devtools/bin/python -m pytest -q tests/runner/test_errand_file.py`, with no skip.
- **Blocked by:** P6.1.
- **Log:**

## P6.3 `pyproject.toml`, ruff and mypy (M)
- **Acceptance:**
  - `pyproject.toml` holds only tool configuration: no packaging, and pytest stays in `pytest.ini`.
  - `[tool.ruff]`:
    - `target-version = "py311"`; `line-length = 120`, the code's width;
    - `src = ["framework"]`; excludes `forge`, `tests/fixtures`, `framework/tools/*/` (plugins loaded by path).
    - **Enforced:** `select = ["E9", "F"]`.
    - **Reported only:** `["B", "UP", "SIM", "RUF"]`, listed in the live doc with their counts.
  - What `E9` and `F` find in `framework/` is fixed: unused imports and names, undefined names, and redefinitions. Each fix is behaviour-free, checked by the fast suite. A finding whose fix would change behaviour gets `# noqa: <code>` with a reason, listed in the log.
  - `[tool.mypy]`:
    - `files = ["framework/runner/runs.py", "framework/runner/record.py", "framework/runner/identity.py"]`;
    - `python_version = "3.11"`, `ignore_missing_imports = true`, `check_untyped_defs = true`.
    - mypy passes on those three, with fixes that change annotations, not behaviour.
- **Files:** `pyproject.toml` (new); the files ruff and mypy name.
- **Check:**
  - `~/Himinbjorg/devtools/bin/ruff check framework`;
  - `~/Himinbjorg/devtools/bin/mypy`;
  - then the fast suite (`tests/runner -m 'not slow'`).
- **Blocked by:** P6.1.
- **Log:**

## P6.4 `make check` (XS)
- **Acceptance:** `make check` runs, in order:
  1. `ruff check framework`;
  2. `mypy`;
  3. `python -m pytest -q tests/runner/test_imports.py`, the import layers;
  4. the fast suite, `python -m pytest -q -m 'not slow'`.

  It does not run `make all`. It uses `$(HEIMDALL_MACHINE)/devtools/bin/` for the tools when present, and says "make the dev venv: env/devtools.sh" when absent.
- **Files:** `Makefile`.
- **Check:** `make check`.
- **Blocked by:** P6.3.
- **Log:**
