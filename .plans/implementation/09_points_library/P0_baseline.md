# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** the counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** none.

## Log
- 2026-11-14, at `5992ebf` (round 03a closed; only plan files changed since `a6621b8`, where 03a's 3.2 ran it): **2376 passed, 2 failed, 11 skipped**, `tests/runner -m 'not slow'`. The 2 failures are round 01's baseline stale pages (`test_docs.py`'s `plots-statistics.md` and the rank table).
