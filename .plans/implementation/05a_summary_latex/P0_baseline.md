# Phase 0 · Baseline

### Step 0.1 · The fast suite's state; the profile taken (XS)
- **Acceptance:** round 04's `Profile.md` exists with its six items (the profile measured the matplotlib summary before this round changes it); the fast suite's counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** round 04 step 1.4.

## Log
- **0.1 done (2026-11-15).** Round 04's step 1.4 is done (`641df9b`, its `Profile.md`: the summary is 47.7 s, 12.9% of a `--stats-only` on the copy, measured on the matplotlib layout before this round changes it). `tests/runner -m 'not slow'` at `ac9d765`: **2525 passed, 2 failed, 11 skipped**; the two are the baseline's, `test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` and `::test_the_rank_table_is_the_runners`.
