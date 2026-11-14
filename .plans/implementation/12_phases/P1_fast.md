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
- **1.1 done.** R1: `paths._FOUND`, keyed by `(str(start or cwd), $HEIMDALL_WORK)`, filled by `find_work` (a refusal is not kept), cleared by `paths.forget_work()`; `paths.reset()` calls it; `tests/conftest.py::the_work_dir_is_found_afresh` (autouse) clears it before and after each test. Found by the fast suite: a process that makes or renames a marker must forget, or it keeps "no work dir": `migrate --names` (`cli.py`, beside its `_search.cache_clear()`) and `setup.setup` (at its end) call `forget_work()` (`test_migrate.py::test_a_work_dir_from_before_the_rename_takes_heimdalls_names` failed without it: `not inside a work dir`). Test: `test_paths.py::test_the_work_dir_is_found_once_a_process_for_a_start_and_a_heimdall_work` (the answer kept after the marker goes; another `HEIMDALL_WORK` found again; after `forget_work`, refused); not run on the old code, which has no `forget_work` for the conftest fixture to call. Check: `test_paths.py test_workdirs.py test_workdir_repo.py` 73 passed; fast suite **2401 passed, 2 failed (baseline), 11 skipped**. Timing after, A2's `--plan` as 0.1: 22.56, 22.58, 22.68, 22.61 s (from 23.6 warm): `check_cards` is the rest.
