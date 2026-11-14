# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** the counts (passed, failed, skipped) and any failing test's id at `e6c695a`, written in this log. A test that fails here is not this round's to fix: it is named, and later steps compare against it.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Files:** this file only.
- **Blocked by:** none.

## Log
