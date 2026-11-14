# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** the counts and any failing test's id at `e6c695a`, in this log. A failure here is named, not fixed.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** none.

## Log
- 2026-11-14, at `b7b5727` (rounds 01 and 02 closed; neither touched the plot command): **2364 passed, 2 failed, 11 skipped**, `tests/runner -m 'not slow'`, as round 02's 3.2 ran it at `01957fe` (only plan files changed since). The 2 failures are round 01's baseline stale pages.
