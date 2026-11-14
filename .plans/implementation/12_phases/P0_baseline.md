# Phase 0 · Baseline

### Step 0.1 · Round 11a closed; the fast suite; the timing before (XS)
- **Acceptance:** `config/` is written by a planned run (`grep -n "def write_given" framework/runner/record.py`); the counts and any failing test, in this log; `heimdall run <A2's config> --plan` from the scratch copy, timed three times warm (`time`), and `python -m cProfile -s cumtime` of one, its top ten in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** round 11a.

## Log
