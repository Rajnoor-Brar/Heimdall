# Phase 0 · Baseline

### Step 0.1 · The fast suite's state (XS)
- **Acceptance:** rounds 02 and 05a are closed (their commits in `git log`, `paper.py` gone, `metrics.glyph` present); the counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 02, 05a.

## Log
