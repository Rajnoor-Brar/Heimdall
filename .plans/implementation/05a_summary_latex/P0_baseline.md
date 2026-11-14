# Phase 0 · Baseline

### Step 0.1 · The fast suite's state; the profile taken (XS)
- **Acceptance:** round 04's `Profile.md` exists with its six items (the profile measured the matplotlib summary before this round changes it); the fast suite's counts and any failing test, in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** round 04 step 1.4.

## Log
