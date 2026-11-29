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
  - 2026-11-29, before the fetch: `pip install --dry-run --ignore-installed --report` on the base's Python 3.12.15 (pip 26.2.1). With `--system-site-packages` the base's pytest 9.1.1, pluggy, iniconfig, packaging, Pygments and typing_extensions are used, not fetched. Fetched, each a wheel from `files.pythonhosted.org` (sizes by `Content-Length`, jsonschema's and attrs' by pypi.org's JSON API): ruff 0.17.6 (`ruff-0.17.6-py3-none-manylinux_2_17_x86_64…whl`, 10,645,279 B); mypy 2.4.1 (`mypy-2.4.1-cp312-cp312-manylinux2014_x86_64…whl`, 15,553,666 B); ast_serialize 0.13.1 (cp39-abi3, 1,313,260 B); librt 0.17.0 (cp312, 623,563 B); rpds-py 2026.9.1 (cp312, 371,261 B); jsonschema 4.26.0 (90,630 B); attrs 26.1.0 (67,548 B); pathspec 1.1.1 (57,328 B); pytest-xdist 3.8.0 (46,396 B); execnet 2.1.2 (40,708 B); referencing 0.37.0 (26,766 B); jsonschema-specifications 2025.9.1 (18,437 B); mypy_extensions 1.2.0 (5,114 B). About 28.9 MB in all. `files.pythonhosted.org` was slow: a 15 s read timed out once, and the dry run needed a 60 s timeout.
  - 2026-11-29, `82e4af7`: the venv made with `--system-site-packages` on the base's Python and the four installed at the pins (13 wheels), 108 MB on disk. Check: `import yoda, jsonschema, xdist` ok; ruff 0.17.6; mypy 2.4.1.

## P6.2 The jsonschema test runs (XS)
- **Acceptance:** `test_errand_file.py:274`'s test runs under the dev venv's Python and passes. Under the base's, it still skips, with its reason.
- **Check:** `~/Himinbjorg/devtools/bin/python -m pytest -q tests/runner/test_errand_file.py`, with no skip.
- **Blocked by:** P6.1.
- **Log:**
  - 2026-11-29, no change needed: with jsonschema in the dev venv the test runs. Check: dev venv, 27 passed, no skip; base, 26 passed, 1 skipped ("could not import 'jsonschema'").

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
  - 2026-11-29, `85bc4fe`, `a593c8a`, `87b1077`, `cec6d2d`. Ruff found 38: two `invalid-syntax` (3.12-only f-strings in `house_explain.py`, rewritten), 22 F401, 9 F811, 3 F402 (loop names renamed), 2 F541, 2 F841. No `# noqa` was needed. mypy found 12 in `runs.py` and `record.py`; `identity.py` was clean. Reported only: B 87, UP 22, SIM 26, RUF 314. Check: ruff "All checks passed!"; mypy "no issues found in 3 source files"; the runner suite in hunt runs 2 to 5, 3040 passed each.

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
  - 2026-11-29, `521e0d6`. With no dev venv (`HEIMDALL_MACHINE=/nonexistent`), it says "make the dev venv: env/devtools.sh" and exits 2. Check: `taskset -c 0-5 nice -n 10 make check` exit 0: ruff passed, mypy passed, test_imports 9 passed, fast suite 3184 passed, 2 skipped.
