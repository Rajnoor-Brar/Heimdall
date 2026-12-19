---
id: live-overhaul-app
summary: the new tree's watcher and app (round 63 P9): what it reads, how it shows numbers, its asks
affects: runner, verify
---

# The overhaul's watcher and app, while they are built

What the new tree's watcher (`core/watcher/`) and app (`core/ui/`) do. [overhaul](overhaul.md) says what holds for the new tree as a whole.

**Now holds:**
- `core.watcher.find` finds a Run's staff by listing `live/`: `overseer.state` and `foremen/*.state`. The number of foremen and workers is whatever it finds. When a launch has ended (no `live/endpoint` and no live `.state`), it reads the last view in `logs/<attempt>/state/` and the `end` line in `attempts.jsonl`. A file is read again only when its `stat` changes.
- `core.watcher.view` turns those files into `RunView`, `ForemanView`, `WorkerView`, `PointView` and `ToolView`.
  - Every number is the one the staff wrote, with its `method`. The watcher sums, averages and estimates nothing, and a test checks its source for arithmetic on a state field.
  - Its one measurement is how long ago it saw each file's `seq` move, by its own monotonic clock. It never compares a file's `written_ms` with its own clock.
  - A file unmoved past `lost_after` makes its rows `unheard <age>`. This is shown beside the overseer's own `health` for a foreman.
  - A number the staff leaves at 0 because nothing measured it (a worker's RSS) is not shown.
  - A tool with no total is a spinner.
  - A point with no task in this launch (left out by `--points`) is shown as `not in this launch`. The overseer marks it with `PointRow.in_launch = false` and leaves it out of every total.
- `core.watcher.logs` reads the attempt's staff `.avro` at a chosen criticality (Warning by default) and a task's tools' logs, through `core.logging.read`, worded by `schemas/logs.toml`.
- `core.ui.app.HeimdallApp` is the app: its tabs sit in one `ContentSwitcher`, its themes come from `schemas/style/ui_themes.toml`, and its styles are `core/ui/styles/*.tcss`. The themes and styles are carried from the prototype. The Watch tab (`core.ui.screens.watch`) re-reads the Run every `refresh` (1 s) and shows:
  - the header and its stage strip;
  - the foremen, and the selected foreman's workers, each tool a bar, or a spinner when it has no total;
  - the points;
  - the staff's log.
  The foreman, worker and point tables are Line-API views (`core.ui.widgets.line_table`): they draw only the rows in view and redraw only the rows that changed.
- Keys: `m` shows each number's method, and `l` folds the log. `s`, `p`, `r` and `k` write a stop, pause, resume or kill ask into `live/asks/`, as the CLI does. `c` asks to cancel the selected worker's task. `d`, `q` or Ctrl-C leaves the app, and the Run is unchanged. The app opens no socket.
- Its snapshots are compared by `tests3/core/ui/snap.py`, our own helper (V624).

**Stable pages need:** at the merge, a page for the app and the watcher.
