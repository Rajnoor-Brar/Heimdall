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

P10d5 remains incomplete; P10e1 has not started. Before further implementation, the developer must answer the stop-rule question (resume diagnosis/fixes) and whether the named path-dependent exception applies regardless of suite. Preserve the existing uncommitted ports and fixes. Then diagnose the proven failures, run the full fast suite again, and run the full slow suite under the agreed gate before any switch.
