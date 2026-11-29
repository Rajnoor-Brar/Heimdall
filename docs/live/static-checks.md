---
id: live-static-checks
summary: the dev tools (ruff, mypy, pytest-xdist, jsonschema) in a venv of their own on the base's Python
affects: testing
issue: I-13
---

# The dev tools (live)

## Now holds

- The dev tools live in `<Himinbjorg>/devtools`, a venv on the base's Python made with `--system-site-packages`, so it sees the base's packages (pytest, YODA) and adds ruff, mypy, pytest-xdist and jsonschema, pinned by `recipes/devtools.txt`. `env/devtools.sh` makes it, with the stack loaded; the base and its lock are not touched.
- `pyproject.toml` holds only the tools' settings (no packaging; pytest's stay in `pytest.ini`). Ruff reads `framework/` as Python 3.11 at 120 columns, and leaves out `forge/`, `tests/fixtures/` and `framework/tools/*/` (plugins loaded by path).
- **Enforced:** ruff's `E9` (syntax) and `F` (pyflakes: unused imports and names, undefined names, redefinitions). `devtools/bin/ruff check framework` passes.
- **Reported only,** not enforced, with their counts in `framework/` on 2026-11-29: `B` 87, `UP` 22, `SIM` 26, `RUF` 314. `ruff check framework --select B` (and so on) lists them.
- **mypy** checks `runs.py`, `record.py` and `identity.py` as Python 3.11, missing imports ignored, untyped bodies checked. `devtools/bin/mypy` passes.
- `make check` runs, in order and stopping at the first failure: ruff, mypy, the import layers (`tests/runner/test_imports.py`), then the fast suite, each from `$HEIMDALL_MACHINE/devtools/bin/`. It builds nothing (never `make all`), and with no dev venv it says "make the dev venv: env/devtools.sh" and exits 2. Run it light: `taskset -c 0-5 nice -n 10 make check`.
- The suites still run on the base's `python`. `"$HEIMDALL_MACHINE/devtools/bin/python" -m pytest …` runs them with jsonschema and xdist besides.

## No longer holds

- No dev tool was installed anywhere: no linter, no type checker, and the jsonschema test always skipped.
- Two f-strings in `house_explain.py` parsed only on Python 3.12 (a quote of the string's own kind inside a replacement field).

## Decisions

- **V446** The dev tools live in `~/Himinbjorg/devtools/`, apart from the base: a base rebuilt or relocked never carries them, and they never move a package the stack was built against.
- **Off the plan** (round 13's implementer, awaiting the developer's yes): the two 3.12-only f-strings are rewritten to parse on 3.11, the same strings, rather than ruff's target raised; `record.py` reads `plan.folders` through `_folders`, a `cast` that checks nothing, and `runs.alive` returns None for a missing pid, as its caught `TypeError` did; and `make check` runs pytest on the dev venv's Python, so the jsonschema test runs in it.

## Stable pages need

- `testing`: the dev venv, the suites run with it, and the enforced and reported rules.
