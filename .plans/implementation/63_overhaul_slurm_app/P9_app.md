# Round 63 · P9 · The watcher and the app

Design 06, whole; 07 P9a–c; 02 § `.state`, § Asks. The prototype in `~/Sandbox` (`heimdall_ui/`, 4,556 lines with `heimdall_state/`; its spec `docs/superpowers/specs/2026-12-15-textual-ui-prototype-design.md`) is read, and its widgets and styles are carried in. Its own state model (`heimdall_state/`) is not: the view model reads round 62's `OverseerState`, `ForemanState`, `WorkerRow` and `ToolRow` (`core/logging/state.py`). Textual 8.2.8 and Rich 15 are in `venv3` already (through the base). Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

### P9a · The watcher's view (S)

- **Acceptance:**
  - `framework3/core/watcher/` finds a Run's staff by listing `live/` (`overseer.state`, `foremen/*.state`), reads each file only when its `stat` changed and its `seq` moved, and gives a view model (`RunView`, `ForemanView`, `WorkerView`, `PointView`, `ToolView`) holding each number as written with its `method`.
  - Its one measurement (06, R7): the time since it last saw each file's `seq` move, on its own monotonic clock. Rows of a file unmoved past `lost_after` are `unheard <age>`. It never subtracts a file's `written_ms` from its own clock.
  - The end: with no `live/endpoint` and no `.state`, it reads `logs/<attempt>/state/` and `attempts.jsonl`'s `end` line.
  - Logs: the staff's `.avro` at a chosen criticality and above (default Warning), and a task's tools' logs (`.avro`, packed `.parquet`, `.log`, `.log.zst`), all through `core.logging.read`, worded by `schemas/logs.toml`.
  - A number the staff leaves unfilled is not shown (`Outcome.peak_rss_mb` is 0 until I-281 closes).
  - A point of the configuration with no task in this attempt (left out by `--points`: `work.db` holds it `open`, as round 62's review saw) is shown as not in this launch, never as pending, and counts in no total.
  - Cases from recorded `.state` fixtures: a direct run, a Slurm run with a lost foreman, a finished run. A test reads `core/watcher/`'s source and finds no arithmetic on a field read from a `.state` (no `+ - * /` beside a state field's name), as 07 asks.
- **Check:** `$T3 tests3/core/watcher`.
- **Files:** `framework3/core/watcher/` (`find.py`, `view.py`, `logs.py`), the fixtures (`tests3/core/watcher/fixtures/*.state`, written by the staff in a test, then kept), the tests.
- **Seam:** files on disk; no process.
- **Blocked by:** P0.
- **Log:** 2026-12-20 · `ad8b34e1` · checked 2026-12-20: 15 passed; fixtures written and read (`3fc76e9f`: `overseer.state` now names its scheduler and job; no machine's name in a fixture). Off the plan: `PointRow.in_launch`, set by the overseer.

### P9b · The Watch tab (M)

- **Acceptance:**
  - `framework3/core/ui/` holds the app's frame (`app.py`, `styles/`, `widgets/`) and the Watch screen, carried from the prototype's `watch_view.py`, `chrome.py`, `formatting.py` and `styles/watch.tcss`, and rewired to P9a's view model: the run header, the stage strip, the foreman table, a foreman's worker rows (a task's tools, each a bar, or a spinner when its total is unknown), the point table, the log panel.
  - Every number shows its method on a key (`m`).
  - The point and worker tables are Line-API views (`ScrollView` with `render_line`), fed only the rows in view. A view of 2,000 points scrolls with no `DataTable`, and a beat that changes one row redraws only that row (a test counts the lines rendered).
  - Asks from the Watch tab: `s` stop, `p` pause, `r` resume, `k` kill, `c` cancel the selected task. Each writes `live/asks/` through `core/execution/asks.py`, as the CLI does. The app never opens a staff socket.
  - `d` or Ctrl-C leaves the app; nothing of the run changes.
  - Snapshot tests (Q1 a): the Watch tab rendered from each of P9a's three fixtures at 120×40 and 80×24, compared with SVGs kept in `tests3/core/ui/snapshots/`.
- **Check:** `$T3 tests3/core/ui/test_watch.py`.
- **Files:** `framework3/core/ui/app.py`, `screens/watch.py`, `widgets/`, `styles/`, `tests3/core/ui/snap.py` (Q1 a), the tests and snapshots.
- **Seam:** Textual's `App.run_test()` and its pilot, over P9a's fixtures.
- **Blocked by:** P9a.
- **Log:** 2026-12-20 · `23ffa4c0` · checked 2026-12-20: 13 passed; snapshots written and read (`a8f49896`: the header's styles applied, so the tab fits its screen; `bf23a40c`: a gone foreman has no health).

### P9c · The other tabs, the plain watch, the entry (M)

- **Acceptance:**
  - The Runs tab lists Runs found by A17's scan (each registered work dir's `records/**/logs/attempts.jsonl`, read only): AER, last attempt, its verdict or live state, when. Run (compose a `heimdall run` and launch it), the AER picker and the command screen are carried from the prototype (`runs_view.py`, `run_view.py`, `aer_view.py`, `command_view.py`, `selector_menu.py`), rewired to the new tree.
  - `env/heimdall3` with no argument opens the app on Runs; `env/heimdall3 runs -w [AER]` opens it on Watch (that Run, or the newest live one); `env/heimdall3 run … ` on a terminal without `--wait` or `--detach` opens Watch on its Run (06's table, A16).
  - `runs -w … --plain`, or a stdout that is no terminal, prints plain lines through Rich: each change, and the run's line once a minute, worded by the catalogue. It replaces round 62's `--wait` lines, which become `runs -w --plain`'s.
  - Snapshot tests for Runs, Run and the command screen, from fixtures.
  - `env/heimdall3 run … --plan` prints the plan and launches nothing, through `core/ui/printers/plan.py`: today's `session_plan.print_plan` (`session_plan.py:364`) copied (`COPIED.toml`), with the `test_sweeps.py` case that calls it copied into `tests3/` (round 61's postponed item, I-274). The plot checks before planning stay round 64's.
- **Check:** `$T3 tests3/core/ui tests3/core/cli`.
- **Files:** `framework3/core/ui/screens/`, `framework3/core/ui/printers/plan.py`, `framework3/core/cli/runs.py`, `__main__.py`, `run.py`, `COPIED.toml`, the tests.
- **Seam:** the app under `run_test()`; the entry as a subprocess for the plain lines.
- **Blocked by:** P9b.
- **Log:** 2026-12-20 · `efe0ae3d` · checked 2026-12-20: `tests3/core/ui` and `cli` 29 passed, tab snapshots read (`d275534a`); `--wait` says lost again when the overseer is gone (`0222e10d`). `test_entry.py` and `test_direct_demo.py` read `--wait`'s new plain lines.

### P9d · `runs`' asks (S)

- **Acceptance:**
  - `env/heimdall3 runs -s|-p|-r|-c <task>|--jobs N <AER>` writes the ask (02 § Asks) through `asks.py`; a second `-s`, or `--force`, is `kill`, which also `scancel`s every job the published `work.db`'s `staff` names (02: so a dead overseer cannot block a kill).
  - `runs <AER>` prints the Run's state once, plain.
  - Tests on a direct run of the fixture work: stop, pause and resume take effect within `state_every`; kill with a fake `scancel` on `PATH` cancels the named jobs.
- **Check:** `$T3 tests3/core/cli/test_runs.py`.
- **Files:** `framework3/core/cli/runs.py`, the test.
- **Seam:** real launches; Slurm's command faked.
- **Blocked by:** P9c, P7a.
- **Log:** 2026-12-20 · `59f8b725` · checked 2026-12-20: 3 passed (`40d2a2d8`: the test waits for the detached run's endpoint).

**Phase end:** `$T3 tests3` whole (with `-m slow` once, alone); `lint-imports`; the old tree untouched but by merges.
