# P10d5 pickup · failed fast-suite run

2026-12-21, stage 3. Plans are read and updated only in the main checkout; implementation stays in `~/Github/Heimdall-3`, branch `overhaul`, HEAD `884bf1d2`. No code changed or committed during this pickup.

## Checks

With the stack loaded, alone, under `systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 taskset -c 0-5 nice -n 10`:

```sh
~/Himinbjorg/venv3/bin/python -m pytest -q tests3/test_ledger.py tests3/test_copies.py tests3/golden tests3/core/cli/test_plan.py tests3/core/cli/test_readers_a.py tests3/core/errand/test_derived_axes.py tests3/core/tools/test_library_run.py tests3/core/tools/test_snapshot_run.py tests3/core/tools/test_serials_run.py
```

Output: `559 passed in 157.27s (0:02:37)`, exit 0. All 89 untracked Python files parsed with `ast.parse`; `git diff --check` passed.

Then the full pre-switch fast suite, with the same environment and limits:

```sh
~/Himinbjorg/venv3/bin/python -m pytest -q tests3 -m 'not slow'
```

Output: `19 failed, 2093 passed, 3 skipped, 161 deselected, 14 warnings in 1240.64s (0:20:40)`, exit 2 after the implementer sent SIGINT only to this session's verified pytest PID. This is an interrupted, incomplete suite, not its full failure count. The full output remains at `/tmp/heimdall-round65-fast.log` on this machine. No other pytest session was running before the run; no pytest or `forge/scratch` process remained after it. No files were restored.

Monitoring caveat: a child process's inherited `PYTEST_CURRENT_TEST` named the foreman comparison after that label had become stale. It did not prove the suite was stuck there; the interrupt's stack was in NumPy.

## Proven failures; causes not yet diagnosed

- Completion: `AssertionError: ['run intensity']` at `tests3/core/cli/test_complete.py:83`. The pending `--intensity` parser accepts names as well as numbers; the completion coverage check rejects its missing kind.
- UI: the runs tab and watch cases report `AttributeError: 'NoneType' object has no attribute 'color'` at `style_color = style.color`; secondary output includes missing `#page-switcher`, `#summary-methods`, `LogPanel`, a scroll offset of 0 instead of 1500, and a missing task-log screen. These are 17 failed cases, not 17 independently established defects.
- Pythia diagnosis: `said` is `''`, so its expected `PYTHIA Error in ProcessLevel::init: all processes have vanishing cross sections` prefix is missing (`tests3/integration/test_app_pythia.py:172`). Contradiction with Implementation_Notes: this documented path-dependent case is unmarked, so it runs in the fast suite, not only the slow suite. The approved exception currently names the pre-switch slow suite; widening it requires the developer's answer.

```text
FAILED tests3/core/cli/test_complete.py::test_every_argument_of_every_command_has_a_kind_or_is_free_text
FAILED tests3/core/ui/test_tabs.py::test_each_tab_as_its_snapshot[runs]
FAILED tests3/core/ui/test_tabs.py::test_enter_on_a_run_watches_it
FAILED tests3/core/ui/test_watch.py::test_the_watch_tab_as_its_snapshot[direct-size0]
FAILED tests3/core/ui/test_watch.py::test_the_watch_tab_as_its_snapshot[direct-size1]
FAILED tests3/core/ui/test_watch.py::test_the_watch_tab_as_its_snapshot[slurm_lost-size0]
FAILED tests3/core/ui/test_watch.py::test_the_watch_tab_as_its_snapshot[slurm_lost-size1]
FAILED tests3/core/ui/test_watch.py::test_the_watch_tab_as_its_snapshot[finished-size0]
FAILED tests3/core/ui/test_watch.py::test_the_watch_tab_as_its_snapshot[finished-size1]
FAILED tests3/core/ui/test_watch.py::test_two_thousand_points_scroll_and_one_change_redraws_one_line
FAILED tests3/core/ui/test_watch.py::test_an_ask_key_writes_its_ask[s-stop]
FAILED tests3/core/ui/test_watch.py::test_an_ask_key_writes_its_ask[p-pause]
FAILED tests3/core/ui/test_watch.py::test_an_ask_key_writes_its_ask[r-resume]
FAILED tests3/core/ui/test_watch.py::test_an_ask_key_writes_its_ask[k-kill]
FAILED tests3/core/ui/test_watch.py::test_cancel_asks_for_the_selected_workers_task
FAILED tests3/core/ui/test_watch.py::test_methods_show_and_detach_changes_nothing
FAILED tests3/core/ui/test_watch.py::test_l_on_a_worker_row_opens_its_tasks_logs_and_escape_goes_back
FAILED tests3/core/ui/test_watch.py::test_l_with_no_row_focused_folds_the_staff_log
FAILED tests3/integration/test_app_pythia.py::test_a_failed_init_is_asked_again_and_pythias_own_reason_quoted
```

## Resume

P10d5 remains incomplete; P10e1 has not started. The developer approved resuming diagnosis/fixes and applying the three named path-dependent exceptions regardless of suite. Preserve the existing uncommitted ports and fixes. Diagnose the proven failures, run the full fast suite again, and run the full slow suite under the agreed gate before any switch.

### Diagnosis after the developer's answer

- Completion: the pending parser removes numeric `choices` to accept intensity names, so the completion walker needs a kind for `run intensity`. The added regression checks `verbose`, `--intensity=traces`, and all six names and numbers.
- UI: `LineTable.render_line` returns `Strip.blank(width)` below its rows, which creates a segment with `style=None`. Textual's monochrome filter reads `style.color` without a None guard. The added regression renders empty and populated tables with `NO_COLOR=1` and passes a blank line through the real filter.
- RED check, alone under the round's limits: `pytest -q tests3/core/cli/test_complete.py::test_intensity_completes_names_and_numbers tests3/core/ui/test_line_table.py`: `3 failed in 1.40s`, each for its intended missing completion or missing style. This is the deliberate regression check authorised by the diagnosis/fix answer.
- Completion GREEN: `tests3/core/cli/test_complete.py`: 25 passed in 10.29s, committed as `d8833ac3` on `overhaul` with the pending intensity parser and its live doc.
- UI GREEN: blank-line regressions 2 passed. The saved snapshots then exposed inherited colour mode and generated namespace differences. The namespace regression first gave 1 failed, 3 passed; changes to actual colours, positions and visible text remain rejected. With fixed colour mode and namespace comparison, the complete `tests3/core/ui` directory gave 27 passed in 5.29s under an inherited `NO_COLOR=1`; saved snapshots were not regenerated.
- The first full rerun then failed during collection: 9 import errors, because this session's added UI `conftest.py` shadowed the root `conftest` that several existing tests import. The colour fixture now lives in `snap.py`, imported by `test_tabs` and `test_watch`; the extra conftest is removed. Verification: 5814 tests collected in 1.25s; `tests3/core/ui tests3/test_copies.py tests3/test_isolation.py`: 36 passed in 5.20s. This correction is part of the authorised UI fix, not a change to production behaviour.

### Completed fast rerun

At `46764b7a`, the whole fast suite finished: `3 failed, 4877 passed, 773 skipped, 161 deselected, 20 warnings in 2389.09s (0:39:49)`, exit 1. Log: `/tmp/heimdall-round65-fast-fixed.log`. No pytest or scratch process remained when checked afterwards. Production code stayed unchanged during the run; additional ported import guards and test-only cleanup were prepared while it ran and still need their own checks.

- `test_foreman::test_an_overseer_killed_and_started_again_keeps_the_running_task_and_takes_its_held_outcome`: every task/launch assertion passed; `live/` additionally held `work.db.1583610.tmp` and its journal. This is the killed predecessor's publish, not the successor signalled during shutdown. A deterministic regression planting only those publish files failed as intended; the focused run gave `1 failed, 10 passed in 0.73s`. The fix discards only numeric-PID publish temps and journals after taking `overseer.lock`. The lock-refusal check ensures a refused second overseer leaves the active writer's temp untouched. GREEN: import guards, all overseer tests, real killed-overseer recovery and the pooled-shard case: `28 passed in 2.70s`, log `/tmp/heimdall-round65-followup-green.log`. The cleanup fix is committed as `62909ea7`; full suite reruns remain pending.
- `test_shards_run::test_unit_a_shard_is_linked_to_its_library_entry_and_kept_by_prune`: `run --wait` timed out after 300 seconds. The saved database has six done shards and two ready merges, one requeued after a worker died; the foreman later recorded `foreman.orphaned` after 1801.5 seconds. The stderr's closed-socket throttle callback is later evidence, not yet the established cause. Diagnosis continues.
- Pythia's diagnose case remains the approved pre-switch path exception.

Subsequent pytest runs use distinct basetemps under `forge/scratch/v3/pytest/`, preserving this full run's scratch and logs. Ruff at the overhaul's Python 3.12 target passed on all 105 pending Python files; the main config still targets the old tree's 3.11 until the switch.

### Committed ports and checks before the next whole run

- Shared harness `9e47b4cd`; launch seed reuse `933d89c9`; measured record estimates `bd464824`; library-mode boundaries `1d5edf50`; remaining ports and ledger `85689456`. The worktree is clean.
- `-m slow tests3/integration/test_gates_seeds.py tests3/integration/test_library_share.py tests3/integration/test_record_volume.py`: `7 passed in 68.71s`. An earlier invocation without `-m slow` skipped all seven, so it is not counted as verification.
- Original ledger/copies/golden/ports focus plus import guards and UI: `595 passed in 143.41s`, `/tmp/heimdall-round65-ledger-golden.log`.
- The pooled-shard case passed ten actual traced repetitions: `10 passed in 13.38s`; an earlier repeated-node invocation was deduplicated and ran only once. No cause established or product fix claimed.
- The whole ordinary fast gate is now running at `85689456`, `/tmp/heimdall-round65-fast-gate.log`, basetemp `forge/scratch/v3/pytest/f2`. No temporary diagnostic plugin is used for this gate. It has recorded an additional failure near 17%; await the final traceback before assigning its cause.
