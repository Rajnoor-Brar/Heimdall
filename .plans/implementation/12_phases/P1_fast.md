# Phase 1 · Fast configuration

### Step 1.1 · `find_work` memoised (XS)
- **Acceptance:** R1. One answer a process for a start and a `HEIMDALL_WORK`; a test that changes either gets the new one (the fixture); the timing after, in this log.
- **Files:** `framework/runner/paths.py` (`find_work` `:218`), `tests/conftest.py`, `tests/runner/test_paths.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_paths.py tests/runner/test_workdirs.py tests/runner/test_workdir_repo.py`, then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** 0.1.

### Step 1.2 · The covering set; the rest at a point's start (S) ⏸
- **Acceptance:** R2, R3. A fixture sweep with a bad line in one value of one quantity is refused in configuration; a bad line that only one combination makes (a card line from two quantities together) fails that point at its start, named, cause `card`, the rest run; the identity golden test unchanged; `docs/live/phases.md` begun.
- **Files:** `framework/runner/tools.py` (`check_cards` `:1610`, `covering_points`), `framework/runner/cli.py` (`build_plans` `:489-491`), `framework/runner/execute.py` (`run_point` `:641`), `framework/runner/record.py` (`PointPlan.card_checked`); `tests/runner/test_plan.py`, `tests/runner/test_cards_tools.py`, `tests/runner/test_identity_golden.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plan.py tests/runner/test_cards_tools.py tests/runner/test_identity_golden.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_failures.py`
- **Blocked by:** 1.1.
- **⏸** the 480-point `--plan`, three times warm, before (0.1) and after, in this log.

## Log
