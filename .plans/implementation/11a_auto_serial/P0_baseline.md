# Phase 0 · Baseline

### Step 0.1 · Rounds 02 and 09 closed; the fast suite's state (XS)
- **Acceptance:** `library.own_folder` exists (`grep -n "def own_folder" framework/runner/library.py`); the counts and any failing test, in this log; A2's configuration copied into `forge/scratch/11a/configs/` (its config files only, `cp -r`, read-only from the work dir), and its path written in this log, not in the repo.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** rounds 02, 09.

## Log
- 2026-11-14, at `c4efaed` (round 09 closed; its 3.3 ran the suite on that tree): `grep -n "def own_folder" framework/runner/library.py` → `library.py:76`. Fast suite, `tests/runner -m 'not slow'`: **2383 passed, 2 failed, 11 skipped**; the 2 are round 01's baseline stale pages. A2's configuration: a real study's work dir's `configs/` and `heimdall.toml` copied (`cp -r`, read-only, the copy made read-only) to `forge/scratch/11a/` (the work dir copy: `configs/`, `heimdall.toml`; records empty); which configuration is the 480-point one is written only in `forge/scratch/11a/WHICH.txt`, found by counting `sweep.points` of every configuration of the copy.
