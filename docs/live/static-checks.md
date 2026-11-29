---
id: live-static-checks
summary: the dev tools (ruff, mypy, pytest-xdist, jsonschema) in a venv of their own on the base's Python
affects: testing
issue: I-13
---

# The dev tools (live)

## Now holds

- The dev tools live in `<Himinbjorg>/devtools`, a venv on the base's Python made with `--system-site-packages`, so it sees the base's packages (pytest, YODA) and adds ruff, mypy, pytest-xdist and jsonschema, pinned by `recipes/devtools.txt`. `env/devtools.sh` makes it, with the stack loaded; the base and its lock are not touched.
- The suites still run on the base's `python`. `"$HEIMDALL_MACHINE/devtools/bin/python" -m pytest …` runs them with jsonschema and xdist besides.

## No longer holds

- No dev tool was installed anywhere: no linter, no type checker, and the jsonschema test always skipped.

## Decisions

- **V446** The dev tools live in `~/Himinbjorg/devtools/`, apart from the base: a base rebuilt or relocked never carries them, and they never move a package the stack was built against.

## Stable pages need

- `testing`: the dev venv, and the suites run with it.
