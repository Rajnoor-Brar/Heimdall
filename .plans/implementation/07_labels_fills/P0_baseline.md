# Phase 0 · Baseline

### Step 0.1 · The suite; the pages hashed (S)
- **Acceptance:** the fast suite's counts and any failing test, in this log; R1's `before.sha256` written (the fixture Run drawn by root and mpl into `forge/scratch/07/before/`), and its count of PNGs and their backends in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** none.

## Log
