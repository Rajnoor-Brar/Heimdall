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
- **3.3 done.** `docs/live/library-default.md` complete: Now holds the default, the own-folder rule and its line, `--rerun --plan`'s lines, the cluster's line, points of one physics, and the I-135 sentence; Decisions V316–V321 (R1/R3 V316, R2 V319, R5 V320, R6 V321, the default V318, and V317 from 2.1); Stable pages need `outputs` (opt-in wording, own folders, `cp -rL`), `housekeeping` (the flock on a cluster file system), `identity` (`:35`, "unless the errand asks"), `settings-errand` (generated). MAP regenerated. Fast suite at `f892ad5` plus the doc, `tests/runner -m 'not slow'`: **2383 passed, 2 failed, 11 skipped** against 0.1's 2376/2/11: +7 = 3 new tests (1.1's own-folder, 3.1's rerun plan, 3.2's cluster line) and 4 `test_docs.py` cases for the new live page; the 2 failures are the baseline's. Slow suite alone: **52 passed, 2 xfailed** (1548 s) against round 03a's 51/2: +1 is 1.1's `test_library_share.py` case. Design file: Functional §1, §2, §3, §5 marked closed in the working tree (untracked); §4 by the live doc's Stable pages need; §6 is R7's, at the close.

## The round's report

Commits: `a97e4d4` (1.1), `09440e6` (2.1), `fbcbe3e` (3.1), `f892ad5` (3.2), and this one (3.3).
Now holds: `[errand] library` defaults to `true`; a point whose folder in its Run holds anything of its own stays the Run's own (planned with no key, run, skipped and drawn as before, nothing moved), said once a run and by `--plan` with `heimdall library adopt` named; `--rerun --plan` names the Runs a rerun of a pooled point changes; `heimdall cluster` says the flock caveat once; a pooled point whose entry holds only its lock reads `to run`. No library key or identity changed, nothing reruns for the flip, no work dir written. Live doc: `docs/live/library-default.md` (V316–V321). Off-plan decisions: 5, in Implementation_Notes (the tests that fake a run now link, the pins, `state_of`). Open Implementation_Issues: 1, points of one Run or sweep that are one physics share an entry and, run at once, the second is skipped (blocks nothing here; the developer's). For the close: R7's `idea` issue "Library merge and import" in `.plans/Issues.md`.
