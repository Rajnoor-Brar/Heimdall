# Phase 3 · What the user is told; the round's end

### Step 3.1 · `--plan` names the Runs a rerun changes (S)
- **Acceptance:** R5. `heimdall run <A>/<E> --rerun --plan` of an errand whose point another Run links prints the lines; without `--rerun`, nothing.
- **Files:** `framework/runner/cli.py` (the plan's listing; `pool_points`' index reading factored for both); `tests/integration/test_library_share.py`.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_library_share.py -k rerun`
- **Blocked by:** 2.1.

### Step 3.2 · The cluster's line (XS)
- **Acceptance:** R6. `heimdall cluster --dry-run` of a pooling config prints it once; of `library = false`, not at all.
- **Files:** `framework/runner/cluster.py` (`submit` `:215`) or `cli.cmd_cluster` (`:1774`); `tests/runner/test_cluster.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_cluster.py -k library`
- **Blocked by:** 2.1.

### Step 3.3 · The live doc, the full suite, the report (XS)
- **Acceptance:** `docs/live/library-default.md` complete: Now holds the default and the own-folder rule; Decisions R1–R6; Stable pages need: `outputs` (the `cp -rL` sentence), `housekeeping` (the lock on a cluster file system), `settings-errand`; and a sentence that I-135 does not block this. The fast suite, then the slow suite alone, against 0.1; Progress current; the report, which says R7's issue is for the close.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 3.1, 3.2.

## Log
- **3.1 done.** R5: `cli.shared_by_others(plans, entries=None)` reads the index for the pooled points other Runs link too, and serves both `pool_points` (the start's line, unchanged) and `cli.rerun_lines(plans)`, which `print_plan` prints under `--rerun` (`rerun=…`, as `pool_points` is told: `--rerun` with no `--only`). Tests: `test_library.py::test_rerun_plan_names_the_other_runs_a_pooled_point_is_replaced_for` (the lines with `--rerun --plan`; none without `--rerun`; none for the Run that alone links its entry); on the old code it fails at the `rerun pools: 1 library point(s) …` assertion. `tests/integration/test_library_share.py::test_two_errands_share_a_point_and_the_second_runs_nothing` gains the real `--rerun --plan` of the second errand (2 entries, each `linked by T/first/01_one`) and a `--plan` without it. The plan's check `-k rerun` selects only the runner test's name, so the integration file ran whole. Check: `test_library.py` 25 passed; `test_library_share.py` alone, 2 passed.
- **3.2 done.** R6: `cli.CLUSTER_LIBRARY`, Functional §5's line, printed once by `cmd_cluster` before its configurations (a sweep of several says it once) when any of them pools, for a submission and `--dry-run`; not for `--status` or `--cancel`. Test: `test_cluster.py::test_a_pooling_configuration_says_the_librarys_lock_once_and_one_that_does_not_never` (the fixture's errand pools by the default; `library = false` in its configuration, never); on the old code it fails at `cli.CLUSTER_LIBRARY` (no such attribute). Check: `test_cluster.py` 30 passed.
