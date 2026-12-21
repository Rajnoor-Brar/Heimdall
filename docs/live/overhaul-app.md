---
id: live-overhaul-app
summary: the new tree's watcher and app (round 63 P9): what it reads, how it shows numbers, its asks
affects: runner, verify
---

# The overhaul's watcher and app, while they are built

What the new tree's watcher (`core/watcher/`) and app (`core/ui/`) do. [overhaul](overhaul.md) says what holds for the new tree as a whole.

**Now holds:**
- `core.watcher.find` finds a Run's staff by listing `live/`: `overseer.state` and `foremen/*.state`. The number of foremen and workers is whatever it finds. When a launch has ended (no `live/endpoint` and no live `.state`), it reads the last view in `logs/<attempt>/state/` (laid out as `live/` was: `overseer.state`, `foremen/`). A foreman writes its `.state` only while `live/endpoint` exists, so nothing reaches `live/` after the end and the `end` line in `attempts.jsonl`. A file is read again only when its `stat` changes.
- `core.watcher.view` turns those files into `RunView`, `ForemanView`, `WorkerView`, `PointView` and `ToolView`.
  - Every number is the one the staff wrote, with its `method`. The watcher sums, averages and estimates nothing, and a test checks its source for arithmetic on a state field.
  - Its one measurement is how long ago it saw each file's `seq` move, by its own monotonic clock. It never compares a file's `written_ms` with its own clock.
  - A file unmoved past `lost_after` makes its rows `unheard <age>`. This is shown beside the overseer's own `health` for a foreman: `ok`, `slow`, `unheard` or `lost`, and none for a foreman `gone` (it said `Bye`).
  - A number the staff leaves at 0 because nothing measured it (a worker's RSS) is not shown.
  - A tool with no total is a spinner.
  - A point with no task in this launch (left out by `--points`) is shown as `not in this launch`. The overseer marks it with `PointRow.in_launch = false` and leaves it out of every total.
- `core.watcher.logs` reads the attempt's staff `.avro` at a chosen criticality (Warning by default) and a task's tools' logs, through `core.logging.read`, worded by `schemas/logs.toml`.
- `core.ui.app.HeimdallApp` is the app: its tabs sit in one `ContentSwitcher`, its themes come from `schemas/style/ui_themes.toml`, and its styles are `core/ui/styles/*.tcss`. The themes and styles are carried from the prototype. The Watch tab (`core.ui.screens.watch`) re-reads the Run every `refresh` (1 s) and shows:
  - the header and its stage strip;
  - the foremen, and the selected foreman's workers, each tool a bar, or a spinner when it has no total;
  - the points;
  - the staff's log.
  The foreman, worker and point tables are Line-API views (`core.ui.widgets.line_table`): they draw only the rows in view and redraw only the rows that changed. Blank lines carry an explicit style, so the same tables render with `NO_COLOR`.
- Keys: `m` shows each number's method. `l` on a focused worker or point row opens that task's logs (`core.ui.screens.logs`): each tool's records, all at first, `+` and `-` raising or lowering the criticality shown, and its tools' `.log`; `escape` goes back. Elsewhere `l` folds the staff's log. `s`, `p`, `r` and `k` write a stop, pause, resume or kill ask into `live/asks/`, as the CLI does. `c` asks to cancel the selected worker's task. `d`, `q` or Ctrl-C leaves the app, and the Run is unchanged. The app opens no socket.
- Its snapshots are compared by `tests/core/ui/snap.py`, our own helper (V624).
- What opens what:
  - `framework/bin/heimdall` with no argument, on a terminal, opens the app on its Runs tab.
  - `framework/bin/heimdall runs` lists the Runs, and `runs <AER>` prints one Run's state once. An AER may be given as a unique tail of it.
  - `runs -w [AER]` opens Watch on that Run, or on the newest live one. With `--plain`, or when stdout is not a terminal, it prints plain lines through Rich instead: each change, and the Run's line once a minute. `run … --wait` prints the same lines.
  - `run …` on a terminal, without `--wait` or `--detach`, opens Watch on its Run.
- A Run to watch on an emulated Slurm: `tests/m2/slurm_demo.sh <name> [--detach]` (Demo/jets pdf, two foreman jobs at most), its every root and the fake Slurm's state under `<forge>/scratch/v3/m2/<name>/`. Export that Run's roots before opening the app on it.
- The Runs tab lists what `core.watcher.runs` finds. Until the registry (round 65), that is each registered work dir's `records/**/logs/attempts.jsonl` (`workdirs.toml`, read only), plus this work dir's and `$HEIMDALL_RECORDS`. The Run tab composes a `heimdall run … --detach` and launches it. The command tab runs a command of the new tree.
- `run … --plan` prints the plan and launches nothing, through `core.ui.printers.plan` (today's `print_plan`, copied). It speaks of `[local] workers` and says how many and why. It ends with today's plot line.
- `runs -s|-p|-r <AER>` writes a stop, pause or resume ask into `live/asks/` through `core.execution.asks`, and the overseer applies it within `state_every`. `runs -c <task> <AER>` cancels a running task, and `--jobs N` caps the foreman jobs. Only one ask is taken at a time. `runs -l <AER> <task>` prints a task's tools' logs as the app's log screen shows them (`--crit` a criticality and above), and exits 1 when it has none. `-ss`, or `-s --force`, is `kill`: it writes the ask and also `scancel`s the overseer's job (from its `submitted` line) and every job the published `work.db`'s `staff` names as still up, so a dead overseer cannot block a kill.

**Stable pages need:** at the merge, a page for the app and the watcher.
