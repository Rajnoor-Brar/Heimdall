# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** the counts and any failing test's id at `e6c695a`, in this log. A failure here is named and not fixed.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** none.

## Log
- 2026-11-14, at `d3b540e` (round 01 closed on top of `e6c695a`; it touched no statistics code): **2355 passed, 2 failed, 11 skipped**, `tests/runner -m 'not slow'`, taken as round 01's 3.3. The 2 failures are the stale stable pages of round 01's baseline (`scorecmd.py`), not this round's.
