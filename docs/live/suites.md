---
id: live-suites
summary: the fast suite runs from the repo's root, integration's unmarked tests with it; the slow suite alone; -n gives each xdist worker its own scratch root
affects: testing
issue: I-164, I-76
---

# The suites by their commands (live)

## Now holds

- The fast suite is `python -m pytest -q -m 'not slow'` from the repo's root: through `pytest.ini`'s `testpaths` it holds `tests/runner` and `tests/integration`'s unmarked tests, about 22 min. The slow suite is `python -m pytest -q -m slow`, alone, about 50 min. Each with the stack loaded, under `taskset -c 0-5 nice -n 10`, once `pgrep -af pytest` is empty ([work](../rules/work.md), § The suites).
- **`-n`:** `"$HEIMDALL_MACHINE/devtools/bin/python" -m pytest -q tests/runner -m 'not slow' -n 4` ([static-checks](static-checks.md)'s dev venv has xdist). Each worker's roots are its own, `forge/scratch/xdist-<worker id>/`: its work, its shadow Himinbjorg, every `HEIMDALL_*` root `tests/conftest.py` sets. The work's build is made once, by xdist's controlling process, and copied into each worker's work. At most `-n 4`, under `taskset -c 0-5`. The one-session rule holds as before: one pytest session at a time, its workers inside it (their basetemps are xdist's, `forge/scratch/pytest/<worker id>`). A serial run's paths are unchanged. Not yet reliable: round 13's review saw 3 failures in 1 run of 4 (I-76).

## No longer holds

- A round's fast suite was `tests/runner -m 'not slow'`, so `tests/integration`'s unmarked tests ran in no round's suite.
- Under `-n 4` every worker shared `forge/scratch/`: each test's emptied registry was every other's, and 17 and 32 tests failed in two runs.

## Decisions

- None new: the suites are the wrap-up plan's (its I-164 answer).

## Stable pages need

- `testing` (`internals/testing.md:9`): the fast suite from the root, with integration's unmarked tests and its time; the slow one alone; `-n` and each worker's scratch root.
