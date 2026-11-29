---
id: live-live-view
summary: The live view fits its terminal; late watchers get a snapshot and grids; one run.jsonl a run, compacted when clean; Ctrl-C leaves, s stops.
affects: watching, live-runs, events, outputs
---

# The live view (live)

## Now holds

- The live view (`runner/watch.py`, `LiveView.render`) fits its frame to the console's height, read at each refresh, so a resize redraws at the next one (round 02 P1.2). Top to bottom:
  - the summary line, `running R · done D/T · failed F · E ev/s` (`State.summary`): a point skipped as complete counts as done; a stopped one is neither done nor failed; the rate is the running tools' rates added;
  - a rate (a tool's row, the summary line) is per second from 1/s, else per minute from 1/min, else per hour (`watch_reducer.rate`): `18/min`, `4/h`, never `0/s` for a slow step. Only no rate at all reads `0 ev/s`;
  - a blank line, then the running points in full (a heading, a row per running tool, its notes), as before, while they all fit;
  - when they do not, stacked, the longest-running first: each point's heading, then its running tools' rows, with no note and no blank line between points. Past the last point that fits whole, `… and N more`. Only when not even one point fits so, each point on one line: its heading and its slowest tool's row (the least done of its total);
  - every heading of a run is one width: `point   34/2520: <name> ·    38:05`, the number padded to the total's digits, the name to the run's longest point name (`name_width` in the `run started` event, from `stages.started`), the time right-aligned in 8 cells (`HH:MM:SS`). A tool's row sits 6 cells in, and the tools' columns line up across points;
  - with fewer than 4 rows left for points (`LiveView.FEWEST`), no point: only the summary and the keys;
  - a blank line and the keys hint, always on the last row.
- `rich.live.Live` crops what overflows (`vertical_overflow="crop"`), as a guard only: the frame never overflows.
- The plot stage's `stats` step counts as each bar graph is drawn (round 02 P2.1): `bars.draw(…, counted=, phase=)` calls `counted(n)` after the n-th page with rows, then `phase("summary")` before the summary; `statstable.write_set` passes both and no longer counts while it reads. The step's total is still the pages read: which have rows is known only once measured, and a set's count reaches its pages when the set ends.
- Other long steps count by their unit (round 02 P2.2), each a `progress.Reporter` step when one is handed in (`report=`): `library.adopt` (`adopt`, by point), `library.verify` (`verify`, by entry), `house_clean.clean_targets` (`scan`, by planned Run folder). With no bus a step emits nothing, as `heimdall plot`'s do; but `library adopt`, `library verify` and `clean`, in their own process, hand in `progress.counted()`: on a terminal (stderr) one line rewritten in place, `verify: 1,204/2,400 points`, at most every 0.1 s, cleared when the step ends; in a pipe or a log, nothing.
- The pre and post stages count their tools: under a bus, `post._run_stage` opens the stage's section (`── post · <Run>`) with the step `tools`, total the stage's tools, counted as each exits, and closes it `ok` or `FAILED`. The count is emitted by a wrapping bus (`post._Counting`) after the exit event, never from a subscriber: a bus holds its lock while its subscribers hear an event.
- A late watcher gets a snapshot, not the run's every event (round 02 P4.1). `events.Hub` keeps the current run's own events (`run`, `step`, its last 50 `say`s: `Hub.SAYS`), each running point's events since it started, one record an ended point (its ending event with `started`), and a tool's latest progress and line. `Hub.backlog()` sends the greeting, the run's events, one `snapshot` event (`ended`: the records by index; `run` when a sweep's run), the running points' events, then the latest counts. A run alone resets all of it.
- A view takes a snapshot (P4.2): `watch.State.apply` counts each record in the summary line and gives one `("ended", groups)` item, never a block for them; a live point after them is numbered on from them. `watch_reducer.groups_of` sorts ended points into groups, in `watch_reducer.GROUPS`' order (complete, held, done, failed, stopped), each with its hint (`--rerun to run them again`; a held one's holder; `heimdall log <A>/<E>/<R>/<point> says why`, the run's record from its `run started`). A point skipped because another session runs it is `held`, and no longer counts as done.
- Points that ended before the view began print as grids (P5.1, P5.2): a group a verdict, `── <n> point(s) <group> (<hint>)`, then `watch.grid(names, columns, width)`: rows of `columns` names (5) joined by ` | `, cut with `…` to the console's width in the live view (a cell never under 8: fewer columns first), uncut in the plain view and a log. They come from a snapshot, and from a run's start: `State` gathers the run's skips until its first point starts or the run ends. A later skip is its line, as before; points ending while the view is on keep their blocks.
- A grid's names a row is the machine's: `machine.toml`'s `[watch] columns` (1 to 12, 5 by default: `paths.WATCH_DEFAULTS`, `paths.watch_settings()`), read once by each view. Never an errand's or a work dir's. Another key in `[watch]` is refused, naming the one meant. `recipes/machine.template.toml` shows it commented, and the stack build accepts the table (`build_stack.MACHINE_TABLES`) (P5.3).
- A Run's `run.jsonl` holds its last run only (round 02 P6.1). At a run's start `RunLog` moves the one before to `log/<t>.jsonl` beside it (`<t>` its first event's time, `%Y%m%d-%H%M%S` local; `-2`, `-3` when taken: `events.kept_before`), and `log/` keeps the newest `runs - 1` (`[run] log.runs`, 5 by default, counting the run starting; 0 keeps every one). A file of many runs written before moves whole. `heimdall log <A>/<E>/<R> --run N` prints the Nth before the last (refused past what is kept, naming `[run] log.runs`); `heimdall watch --file` reads a `run.jsonl` from its first byte (`status.jsonl` is still appended, and scanned).
- A run that ended clean leaves a compacted log (P6.2): at its `run finished`, when every point ended `done` or `skipped` and `[run] log.compact` is true (the default), `RunLog` rewrites `run.jsonl` (a `.partial` beside it, then `os.replace`) to its `run started`, a line a point by index (its ending event with `index`, `started` and `tools`: each exit's `tool`, `code`, `seconds`), and its `run finished`. A failed or stopped point, `compact = false`, or no `run finished` keeps every event. `heimdall log` prints a compacted one as the header, `   <point>: <verdict> after <time> (<tool> <code> · …)` a point, then the verdict.
- Ctrl-C leaves a followed run running, as `d` does; `s` stops it (round 02 P7.1). At a run's own terminal (`cli.follow_worker`) the keys are `d or Ctrl-C: leave it running · p: pause it · s: stop it` (a drawing: `d or Ctrl-C: leave it drawing · s: stop it`); `s` once is a clean stop, twice a hard one, a third time a kill. `heimdall watch` takes `s` as it takes `q` (one stop), and says `s: stop the run`. A run nothing follows (`--plain`, a pipe, a worker, Slurm, `HEIMDALL_DETACH=never`) still stops on Ctrl-C. `runs -s` and `stop`'s help say "as s in its view does".
- A worker's log says its progress every minute (P7.2): `[run] log.worker_every` is 60 by default (`paths.LOG_DEFAULTS`), as `run.jsonl`'s rate (`RunLog.PROGRESS`); a work dir or a machine that sets it keeps its value.

## No longer holds

- A late watcher is sent "the current run's events so far", each ended point again as a block (events: the watch socket).
- `run.jsonl` holds every run, appended run after run, and `heimdall log` prints them all (events: the run log; outputs: the record's layout).
- Ctrl-C at a run's own terminal stops it; its hint says `Ctrl-C: stop it` (live-runs: a plot job; first-run).
- A worker's progress line comes every 600 s (outputs: `[run] log`).
- A point skipped because another session runs it counts as done.
- A rate under 1/s is rounded to `0/s`.
- `library adopt`, `library verify` and `clean` show no count.

## Decisions

- **V393** The live view fits its terminal: the summary line first, the keys last, the points in full while they fit, else stacked without notes or blank lines, the longest-running first, then `… and N more`; under 4 rows for points, none. A run's headings are one width.
- **V394** A late watcher learns what ended from one snapshot the run's process keeps in memory, a record a point; what the hub keeps grows with points, not events. No file (runtime state stays off disk, 2026-10-03).
- **V395** Points that ended before the view began are grids, a group a verdict in the order complete, held, done, failed, stopped, each with its count and hint; points ending while the view is on keep their blocks.
- **V396** A grid's names a row is `machine.toml`'s `[watch] columns` (1 to 12, 5 by default): the terminal's, never a study's file.
- **V397** A Run's `run.jsonl` is its last run's; the runs before are in `log/`, `[run] log.runs` of them (5, counting the last). An old file of many runs moves whole: no work dir is rewritten.
- **V398** A run whose points all ended done or skipped is compacted to its start, a line a point with its tools' exits, and its end (`[run] log.compact`, true by default); a failed, stopped or killed run keeps every event.
- **V399** Ctrl-C leaves a followed run running and `s` stops it, in its own view and in `heimdall watch`; a run nothing follows still stops on Ctrl-C.
- **V400** A worker's progress line comes every 60 s by default (`worker_every`), as `run.jsonl`'s.
- **V401** A step's count moves with the slow part: the statistics count by bar graph drawn, the summary a phase; `library adopt` and `verify` by point, `clean`'s scan by Run, the pre and post stages by tool.

## Stable pages need

- machine-settings: `[watch] columns`.
- run-log, live-runs: `worker_every` 60 by default.
- live-runs, watching, first-run: Ctrl-C leaves a followed run, `s` stops it; the keys' hints.
- run-log: a clean run's compacted log, `[run] log.compact`, and how `heimdall log` prints it.
- events (the watch socket, `events.md:64`; the run log, `:66`), outputs (`outputs.md:17`, `:73`), live-runs (`live-runs.md:19`): each sentence of **No longer holds**.
- run-log, outputs: one `run.jsonl` a run, `log/` and `[run] log.runs`, `heimdall log --run N`.
- watching, live-runs: the grids of points ended before the view began; a run's complete points at its start as one grid.
- events, watching: the `snapshot` kind and what a late watcher is sent first.
- events: the pre and post stages' section and its `tools` step; `library adopt`, `library verify` and `clean`'s steps.
- outputs: the `stats` step's count moves through the bar graphs, then shows the phase `summary`.
- watching, live-runs: the live view's summary line, its fitting to the terminal's height (points in full, else stacked, `… and N more`, the summary alone under 4 rows), the keys always on the last row.
