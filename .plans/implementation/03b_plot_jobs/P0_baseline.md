# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** rounds 01 and 03a are closed (their commits in `git log`); the counts and any failing test at this round's start, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 01, 03a.

## Log
- **0.1 done.** Rounds 01 and 03a implemented, waiting for review (their Status lines; their commits in `git log`), and rounds 09, 11a, 12, 11b after them. Fast suite at `7fbc0c7` (round 11b's 3.1, run on that tree): `tests/runner -m 'not slow'` **2432 passed, 2 failed, 11 skipped**; the two: `test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` and `::test_the_rank_table_is_the_runners` (the stable rank table lacks `serials` and `configure`), both before this round.
