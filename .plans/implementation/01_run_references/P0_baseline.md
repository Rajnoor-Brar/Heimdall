# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** the counts (passed, failed, skipped) and any failing test's id at `e6c695a`, written in this log. A test that fails here is not this round's to fix: it is named, and later steps compare against it.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Files:** this file only.
- **Blocked by:** none.

## Log
- 2026-11-14, at `9bb5182` (code as at `e6c695a`): **2324 passed, 2 failed, 11 skipped** (209 s), `tests/runner -m 'not slow'`. The two failures are both stable pages that [grand-ranking](../../../docs/live/grand-ranking.md) already lists under "Stable pages need" (`scorecmd.py` is now `rankcmd.py`), waiting for a crystallise: `test_docs.py::test_the_code_a_page_names_exists[stable/guide/plots-statistics.md]` and `test_docs.py::test_the_rank_table_is_the_runners`. Not this round's; later steps compare against them.
