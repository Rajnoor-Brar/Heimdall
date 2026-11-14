# Phase 0 · Baseline

### Step 0.1 · Rounds 11a and 12 closed; the fast suite's state (XS)
- **Acceptance:** `serials.choose` and `configure` exist (`grep -n "def choose" framework/runner/serials.py`; `grep -rn "def configure" framework/runner/`); the counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 11a, 12.

## Log
- **0.1 done.** Rounds 11a (`d2c1f1e`) and 12 (`c865fef`) implemented, waiting for review; `serials.choose` (`framework/runner/serials.py:119`) and `configure.configure` (`framework/runner/configure.py`) exist. Fast suite (`-m 'not slow'`, round 12's 4.3, code as at `c865fef`): **2417 passed, 2 failed, 11 skipped**; the two: `test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` and `::test_the_rank_table_is_the_runners` (the stable rank table lacks `serials` and `configure`), both before this round.
