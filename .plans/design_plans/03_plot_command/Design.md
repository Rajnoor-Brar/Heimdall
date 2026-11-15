# 03 · Design spec

## Today, in the code

- `cmd_plot` (`cli.py:1854`) resolves targets, `plotdoc.load`s each, and calls `plot.draw(doc, kept, drawn, say, stats=…)` through `draw_run` (`cli.py:583-598`).
- `plot._draw_stage` (`plot.py:1682`) calls `_draw(..., table=bool(stats) and not separate)` (`:1698`), and then `measure` when the stats are a pass of their own (`:1699-1700`).
- `_draw` (`plot.py:2014`) clears each set's backend folders (`:2023-2024`), computes the legends' numbers (`_with_statistics`, `:2026`), runs Paint in batches (`_paint`, `:1591`, 200 pages a process, `capture_output=True` at `:1597`), then calls `_tables` **only if `table`** (`:2037`), which clears and writes `statistics/<set>/` (`:1906`).
- What it says is a `say(str)` callable: `plot.py:1918` (stats), `:2036` (root), `:2170` (mpl).
- A run's worker: `runs.spawn` (`runs.py:635`) starts `bin/run <argv> --worker <id>` in its own session, with its output in a log. The client follows it through the Hub socket (`events.py`, V181). `heimdall plot` has no `--worker`.

## P1 · `--no-stats`

- The parser: `draw.add_argument("--no-stats", dest="no_stats")` beside `--stats-only` (`cli.py:124`), and refused together with it.
- `cmd_plot` passes `stats=False` when it is set. No change in `plot.py` is needed for the numbers to stay (C1).
- **The age line:** after the drawing, for each set whose `statistics/<set>/statistics.csv` exists, print its mtime. With none, say `none measured yet`.
- **A `metric` figure** (built at `plot.py:1160` from the table's rows): when this drawing measured nothing, it reads `statistics/<set>/statistics.csv` through the reader `heimdall rank` uses (`rankcmd.py:103`). When that is absent, the figure is skipped and named. The implementer reads how the figure gets its rows today before choosing the seam.

## P2 · The lock

- A lock file per drawing's results root: `results/<A>/<E>/<R>/.drawing.lock` (for `--across`, the errand's across folder; for a copied folder, that folder). `fcntl.flock(LOCK_EX | LOCK_NB)`, held for the whole drawing, including its statistics and report.
- The file holds one JSON line, `{"pid": …, "run": "<id or null>"}`, written after the lock is taken, so a refused second drawing can name the holder. The pid is resolved to a live `[N]` through `house.live_runs()` when it is a worker's.
- Taken in one place, around the body of `draw_run` (`cli.py:583`), so `heimdall plot` and a run's plot stage share it. `--plan` and `rank` never take it.
- Where `flock` may not hold (I-87: Lustre's `localflock`, old NFS) the lock still prevents a clash on one node, which is where two drawings meet. This is said in the live doc.

## P3 · `make_report`

- **Schema:** `[plot.make_report]` in `framework/schema/run.toml`: bool, default false, plot-only (never in an identity), with its note. As a `[plot]` key it is written into the Run's plot document by `plotdoc` and carried by `--style-sync` with no new code. The implementer confirms that by a test.
- **Where:** at the end of `draw_run` (and so of `cmd_plot`'s loop and a run's plot stage), after `plot.draw` returns, still under the P2 lock:
  - skip with a line when `failed > 0`, when the drawing was narrowed (`args.draw_sets`, `args.points`, `args.page_points`), or with `--plan`, `--stats-only`, or `--style-sync` without `--replot`;
  - otherwise call the same entry `heimdall report <A>/<E>/<R>` uses (`report.py`; the implementer names the function), with the Run's folder as its one source.
- A report error raises inside a `try` that prints it and returns 1, so the drawing's pages are kept.
- `--across` gives the errand's across folder as the source.

## P4 · The reporter and its events

**One object replaces `say`.** `Reporter` (a new small module, `runner/progress.py`):

```python
class Reporter:
    def say(self, text: str) -> None            # a line, as say() is today (compatibility for every caller)
    def step(self, name: str, total: int, unit: str) -> None    # a block starts: "plot (root)", "stats", "plot (mpl)", "report"
    def count(self, name: str, done: int, **extra) -> None      # its counter moves: done, and extras (curves=, sets=, bar_graphs=, pass_=)
    def end(self, name: str, line: str) -> None                 # the block's final line
```

- **It emits events,** onto the run's `Bus` in a worker and onto a local `Bus` in-process. The event is a new kind, `step` (not `stage`, which point events carry already: `execute.py:161`, `watch.py:133`): `{"k": "step", "name": …, "state": "started|counted|ended", "done": …, "total": …, "unit": …, "extra": {…}, "line": …}`. `doc:events` and the stream's version `v` follow the rule of `events.py` for a new kind: a reader that does not know it passes over it, which the implementer checks in `watch.py` before relying on it.
- **No new renderer: the reducer learns steps.** `watch.State.apply` (`watch.py:148`) maps a `step` event onto what it already draws: a stage's first step opens a section, a `_Point` whose prefix is `── <stage> · ` and whose name is the Run; each step is a `ToolState` (`status.py:83`) under it, with `tag` the step, `phase` the pass, `done` and `total` its count, `rate` from its counts, and `warning` its extras or a failed page. `ended` sets `running = False`; the stage's last step ending closes the section as a point's end does, with a block. `LiveView._rows` and `PlainView` then draw it unchanged ([Functional](Functional.md) §4).
- **The cost this saves:** two renderers and a second layout. What it asks: a stage's section must not count among the run's points (the heading's `point N/M` is not used, as pre and post do not use it at `watch.py:133-139`), and the Recorder ignores `step` events for point counts (it reads `k == "point"` only, `runs.py:783`).
- **The run log** (`run.jsonl`) keeps `started` and `ended`, and `counted` at most once a minute, as it does for a tool's progress.
- **Paint's live count:** `_paint` swaps `subprocess.run` for `Popen`, reading stdout line by line and sending stderr to a temporary file, so neither pipe can block. Each JSON line (one a page, as parsed at `:1601-1603`) calls `reporter.count("plot (root)", n)`. The outcomes dict and the failure log are built as today. If the lines come only when Paint exits, Paint's page loop gains a `std::flush` after each line (`src/Apps/Paint/`; a Paint rebuild is plot-only and safe).
- **Stats:** `statstable.write_set` is handed the reporter and counts a page as `statistics_of` returns. Bar graphs count apart.
- **mpl:** counts as it draws each page, in-process.
- **Report:** counts figures as they are placed, then `pass_=1`, `pass_=2` around pdflatex.
- **Sweeps:** when drawings run on threads (`plot-stage`), each thread's reporter is plain, and every line is prefixed with its Run.

## P5 · A plot job

- **The worker:** `cmd_plot` on a terminal, unless `--plain`, `HEIMDALL_DETACH=never` or `--plan`, does what `cmd_run` does at `cli.py:1241`: `runs.spawn(argv, run_id, log)`, with `--worker <id>` added to the plot parser (suppressed in help), then follows it. `--detach` returns at once.
- **The entry:** `runs.begin(id, {..., "kind": "plot", "stage": "plotting", "config": <A>/<E>/<R>})`. On the end: the state `done`, `failed` or `stopped`, and the stage cleared.
- **The stage on a run:** `draw_run` (`cli.py:583`), shared by `cmd_run` (`:1738-1752`) and `cmd_plot`, sets `stage = "plotting"` on the entry before drawing, `"reporting"` before `make_report`'s build (P3), and clears it after. That is `runs.update(run_id, stage=…)`; with no entry (in-process, `--plain`) it does nothing.
- **The words:** in `runs.STATES`, `running` becomes `live`. `runs.STAGES = ("running", "plotting", "reporting")`, beside it, the one place stage words are listed. `RunState` gains `stage` (`entry.stage or "running"` when live, else empty) and `shown` (the stage when live, else the state word) ([Functional](Functional.md) §6).
- **The rename's reach,** each a mechanical change found by `grep -n '"running"'`: `runs.state_of` (`runs.py:544-545`); `house._going` (`:528`), the unrecorded row (`:536`, which shows `running (unrecorded)`, a stage), the listing (`:731`), `STATE_STYLE`; `cli.py` `:2221`, `:2292`, `:2358-2367`, `:2391`, `:2473`. Not touched: a point's status `running` (`record.py:349`, `house.py:1085`, `:1095`), which is a point's and already reads as the stage does.
- **Shown:** in `house.runs_listing`'s `row` (`house.py:704`), only the status line: its first part is `shown`, coloured by `STATE_STYLE[shown]` (`running` `bright-cyan`, `plotting` and `reporting` `cyan`); at a stage other than `running`, the next part is the step's `<step> <done>/<total>` (or its phase), from the entry's progress, and `ongoing` is left out. `going` (`:731`) becomes `state.word == "live"`, so the pid line shows for every stage. `house.live_line` ends in `shown`. No other line of a block changes.
- **Filtered:** `house.check_states` accepts `STATES` and `STAGES`; a stage matches `shown`, a state matches the state, so `live` matches all three stages. The queue, `GIVES_TURN` and every waiter read the state alone.
- **Listing (G4):** `house.runs_listing` (`house.py:643`) passes over entries with `kind == "plot"` that have ended, unless `plots=True`; `cmd_runs` gains `--plots` (help: "also the finished plot jobs"). The current list (`house.live_entries`, `:539`) is unchanged: a live plot job is in it.
- **The rename:** "live list", "live job(s)", "live ones", "live runs" become "current list", "current job(s)", "current ones", "current runs" in `cli.py` (`:266`, `:269`, `:283`, `:295`, `:342`, `:2155`, `:2194-2200`, `:2232`, `:2293`, `:2306`, `:2335`, `:2493`, `:2506`) and `house.py` (`:438`, `:540`, `:643-646`, `:772`), and in the tests that assert them; function names (`live_entries`, `live_runs`) are kept, as code. `docs/reference/commands.md` is regenerated. The stable guide `watching.md` is listed under the live doc's **Stable pages need**.
- **Refused on a plot job:** pause (`p`, the pause signal) and `--resume` (they test `entry.kind == "plot"`), and `--jobs`.
- **`--again`:** the relaunch of a plot job runs its argv again, as for a run (`runs.again`).
- **Stopped mid-drawing:** the worker's SIGTERM handler finishes the current batch's bookkeeping. The end line names the sets whose folders were cleared but not completed: `stopped: sets left half drawn: a, b; heimdall plot … --sets a,b draws them`.
- **An older checkout:** `kind` and `stage` are unknown keys, and go to the entry's `extra` (`live-runs`). It derives and shows its own `running`, since no state word is stored. P5's first step proves this with the reader's own code.

## Overlaps

I-129 (tests that list live runs see the machine's own runs; there will be more entries now). I-140 (one ask channel). I-70 (one stage selector). I-36 (`heimdall plan`). 01's `run_ref` for `watch`, `stop` and `--again` of a plot job. 08: a preset may hold `make_report`.
