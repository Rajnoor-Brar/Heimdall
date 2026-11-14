# Phase 3 · Execution from the Run's records

### Step 3.1 · The worker runs what was configured (M)
- **Acceptance:** R6. A queued run, its config edited after it was queued, runs what was queued (its points' cards are the queued ones); a point whose identity changed after configuration (the test changes a recorded `exe_sha256` in a scratch copy, never a real binary) is failed before its tool runs, named, cause `changed`; an unchecked point is checked at its start.
- **Files:** `framework/runner/cli.py` (the worker's start, `build_plans`' `check`), `framework/runner/record.py` (`point.toml`'s `card_checked`); `docs/live/phases.md`; `tests/integration/test_detached_runs.py`.
- **Check:** alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py -k queued`
- **Blocked by:** 2.1.

## Log
