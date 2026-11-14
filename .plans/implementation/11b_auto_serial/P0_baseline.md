# Phase 0 · Baseline

### Step 0.1 · Rounds 11a and 12 closed; the fast suite's state (XS)
- **Acceptance:** `serials.choose` and `configure` exist (`grep -n "def choose" framework/runner/serials.py`; `grep -rn "def configure" framework/runner/`); the counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 11a, 12.

## Log
