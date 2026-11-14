# Phase 0 · Baseline

### Step 0.1 · Round 11a closed; the fast suite; the timing before (XS)
- **Acceptance:** `config/` is written by a planned run (`grep -n "def write_given" framework/runner/record.py`); the counts and any failing test, in this log; `heimdall run <A2's config> --plan` from the scratch copy, timed three times warm (`time`), and `python -m cProfile -s cumtime` of one, its top ten in this log.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** round 11a.

## Log
- 2026-11-14, at `d2c1f1e` (round 11a closed): `grep -n "def write_given" framework/runner/record.py` → found. Fast suite, run on this tree at 11a's 3.2: **2400 passed, 2 failed, 11 skipped**, the 2 baseline stale pages. A2's configuration from `forge/scratch/11a/` (its records, results and cache emptied first: 11a's ⏸ had written records there), `heimdall run <config> <key> --plan`, `taskset -c 0-5 nice -n 10`, `/usr/bin/time`: **23.21 s** (first), then warm **23.58, 23.62, 23.76 s**; `--plan` wrote nothing (no records/, results/ or cache/ after). cProfile (`cli.main` in-process, 29.1 s under the profiler), by cumtime: `build_plans` 28.6 s; `tools.check_cards` ×480, 21.1 s; `subprocess.run` ×482, 19.8 s (`communicate` 19.5 s, `select.poll` 19.0 s: waiting on the checker); `cli._planned_points` 6.4 s; `tools.plan_point` ×480, 6.35 s.
