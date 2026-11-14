# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** rounds 01 and 03a are closed (their commits in `git log`); the counts and any failing test at this round's start, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 01, 03a.

## Log
