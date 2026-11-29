---
id: live-suites
summary: the fast suite runs from the repo's root, integration's unmarked tests with it; the slow suite alone
affects: testing
issue: I-164
---

# The suites by their commands (live)

## Now holds

- The fast suite is `python -m pytest -q -m 'not slow'` from the repo's root: through `pytest.ini`'s `testpaths` it holds `tests/runner` and `tests/integration`'s unmarked tests, about 22 min. The slow suite is `python -m pytest -q -m slow`, alone, about 50 min. Each with the stack loaded, under `taskset -c 0-5 nice -n 10`, once `pgrep -af pytest` is empty ([work](../rules/work.md), § The suites).

## No longer holds

- A round's fast suite was `tests/runner -m 'not slow'`, so `tests/integration`'s unmarked tests ran in no round's suite.

## Decisions

- None new: the suites are the wrap-up plan's (its I-164 answer).

## Stable pages need

- `testing` (`internals/testing.md:9`): the fast suite from the root, with integration's unmarked tests and its time; the slow one alone.
