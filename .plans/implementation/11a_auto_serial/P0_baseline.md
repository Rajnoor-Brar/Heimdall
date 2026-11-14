# Phase 0 · Baseline

### Step 0.1 · Rounds 02 and 09 closed; the fast suite's state (XS)
- **Acceptance:** `library.own_folder` exists (`grep -n "def own_folder" framework/runner/library.py`); the counts and any failing test, in this log; A2's configuration copied into `forge/scratch/11a/configs/` (its config files only, `cp -r`, read-only from the work dir), and its path written in this log, not in the repo.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 02, 09.

## Log
