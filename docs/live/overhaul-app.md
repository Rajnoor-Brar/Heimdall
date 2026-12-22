---
id: live-overhaul-app
summary: the watcher and the app: what it reads, how it shows numbers, its asks
affects: runner, views, watching, verify
---

# The watcher and the app

What the watcher (`core/watcher/`) and the app (`core/ui/`) do. The rest of Heimdall 3: [overhaul](overhaul.md).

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
- `core.ui.app.HeimdallApp` is the app: a top bar (the work dir, its live Runs), a rail of nine pages, and a key bar that shows the keys of the page in front. It reads files, writes asks, and does everything else by running the `heimdall` command whose line it shows (`core.ui.child`). It opens no socket, and leaving it changes nothing of a Run.
  - `core.ui` stands below `core.cli`: `core.cli.app` gives it the commands, read from the CLI's own parser (`core.ui.commands`), and the completers. So a new command or flag is in the app without a line written there. A test holds every command to one page, or to a reason to be left out.
  - **Run** edits one `heimdall run` line: the errands as a tree, the errand's configurations, and the chosen one's settings with where each value comes from. `enter` on a setting writes the `-D` that wins over it; a `-D` that another table is over is said to be. `p` shows the plan, `r` launches with `--detach` and watches the Run and attempt that the launch names.
  - **Runs** lists what `core.watcher.runs` finds in two cards, Current and Past: each registered work dir's `records/**/logs/attempts.jsonl` (`workdirs.toml`, read only), this work dir's and `$HEIMDALL_RECORDS`. The chosen Run opens in place to its attempts, stages and buttons, and stays chosen when it ends. Heimdall 2 Runs left out are counted.
  - **Watch** (`core.ui.screens.watch`) re-reads one Run every `[ui] refresh`: its header, then its foremen as cards, its points (`o`) or its staff's log (`g`). A card shows a section for each task and a row for each tool: its state, rate, count, bar and time left. `+` and `-` change how much.
  - **Results, records, library, sites, work dir, machine** hold the other commands: a form, a picker for what the next argument may be, and under it the command's **About** or its output as it comes (`i` turns between them). A command that would delete or build says so first, and `Do it` follows.
  - A form (`core.ui.widgets.form`, `.slots`, `core.ui.given`) has a field for each argument. One that takes several has `− N +` and N fields. One with set words has them as chips: any number of them for `stages`, `keep` and `formats` (`●` on, `○` off), else one. **Options**, which take a value, and **flags**, which do not, stand in rows of their own. A chosen one stays lit, an option with its field, also when another command was in front meanwhile; a line with a lit option left blank does not run. The chip or field in hand says what it is for.
  - The About is the parser's own help for each argument, and from `schemas/ui_commands.toml` what the command is for, what it writes, deletes or contacts, its guide, and lines to start from. A new command on a page needs an entry there: `test_about.py` holds each to the parser.
  - **Sites** adds a card for each of `machine.toml`'s `[sites]` (`core.ui.sites_facts`): when it last answered and through which profile, this work dir's twin, how Runs go there, what was fetched and what its Runs pushed since. The chosen site's card is open, the others are a line each. It is read from files; a site is reached only by a button, which is a command (`site`, `retrieve`, `unify`, `sites`).
  - **Width:** every page is one column, its panels one over the other, each as tall as what it holds; the page scrolls. Run alone has its three lists (errands, configurations, options) beside each other under the form, from 110 columns; `←` `→` go between them. The frame is at most 150 columns (`formatting.FRAME`) and stands in the middle. Under 40 rows a command page shows its form and lists first, and its output opens over them; `esc` goes back.
  - **A refresh does not flicker:** the same words change nothing, and the screen is laid out again only when something takes another size (`core.ui.widgets.text`). A list keeps what it shows until the new is read. A Run or foreman that is there keeps its entry when another comes. A worker between two tasks keeps its place for 10 seconds (`test_still.py`).
  - Lists are `core.ui.widgets.rows`: a line is made only when it is seen, so a Run of 256 workers is read and drawn within 100 ms.
- A foreman counts the tasks its workers finished and the tries that failed, and works out each tool's rate and time left from its beats (`Bema`, as a task's). It writes them in its `.state`; the app works out none.
- Keys on Watch: `s`, `p`, `r` and `k` write a stop, pause, resume or kill ask into `live/asks/`, as the CLI does; `c` cancels the chosen worker's task. What ends something asks first, and `k` is taken only once a stop was asked. `m` shows each number's method. `l`, or `enter` on a worker or point, opens that task's logs (`core.ui.screens.logs`; `+` and `-` change the criticality, `escape` goes back); elsewhere `l` shows the staff's log. On every page: `[` `]` change page, `ctrl+p` finds any command, `t` changes the theme, `W` the work dir, `?` lists the keys, `q`, `d` or Ctrl-C leaves.
- `machine.toml`'s `[ui]` (`core.ui.settings`, defaults in `schemas/defaults/ui.toml`): the page it opens on, theme, density, refresh.
- Its snapshots are compared by `tests/core/ui/snap.py`, our own helper (V624).
- What opens what:
  - `framework/bin/heimdall` with no argument, on a terminal, opens the app: on Runs when a Run is live, else on Run (`[ui] open`).
  - `framework/bin/heimdall runs` lists the Runs, and `runs <AER>` prints one Run's state once. An AER may be given as a unique tail of it.
  - `runs -w [AER]` opens Watch on that Run, or on the newest live one. With `--plain`, or when stdout is not a terminal, it prints plain lines through Rich instead: each change, and the Run's line once a minute. `run … --wait` prints the same lines.
  - `run …` on a terminal, without `--wait` or `--detach`, opens Watch on its Run.
- A Run to watch on an emulated Slurm: `tests/m2/slurm_demo.sh <name> [--detach]` (Demo/jets pdf, two foreman jobs at most), its every root and the fake Slurm's state under `<forge>/scratch/v3/m2/<name>/`. Export that Run's roots before opening the app on it.
- `run … --plan` prints the plan and launches nothing, through `core.ui.printers.plan` . It speaks of `[local] workers` and says how many and why. It ends with the plot line.
- `runs -s|-p|-r <AER>` writes a stop, pause or resume ask into `live/asks/` through `core.execution.asks`, and the overseer applies it within `state_every`. `runs -c <task> <AER>` cancels a running task, and `--jobs N` caps the foreman jobs. Only one ask is taken at a time. `runs -l <AER> <task>` prints a task's tools' logs as the app's log screen shows them (`--crit` a criticality and above), and exits 1 when it has none. `-ss`, or `-s --force`, is `kill`: it writes the ask and also `scancel`s the overseer's job (from its `submitted` line) and every job the published `work.db`'s `staff` names as still up, so a dead overseer cannot block a kill.

**Stable pages need:** a page for the app and the watcher, in place of `views`; `watching` names its pages and keys.
