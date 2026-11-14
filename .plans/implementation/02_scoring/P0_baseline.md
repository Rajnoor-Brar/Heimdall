# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** the counts and any failing test's id at `e6c695a`, in this log. A failure here is named and not fixed.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** none.

## Log
