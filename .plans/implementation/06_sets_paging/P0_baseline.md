# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** the counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** none.

## Log
- **0.1 done.** `tests/runner -m 'not slow'` at `b22dd74`: **2456 passed, 2 failed, 11 skipped** (180 s); the two: `test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` and `::test_the_rank_table_is_the_runners`, both from before round 03b.
