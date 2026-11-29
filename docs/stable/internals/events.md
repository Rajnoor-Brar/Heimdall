---
id: events
summary: how a tool's status reaches the views: pipes, filter rules, digests, the event stream and its listeners, the views
code: framework/runner/status.py, framework/runner/events.py, framework/runner/watch.py
---

# Status, events and views

## From tool to runner

| Tool | Channel | Read by |
|---|---|---|
| `status = "standard"`: our apps, module programs, `heimdallkit` tools | JSON lines on `$HEIMDALL_STATUS_FD` | `status.Reader`, a pipe per process |
| `status = "filters"`: every other tool | stdout and stderr | the same reader, each line matched against `filters.toml` |
| any tool with a `filters.toml` | stdout and stderr too | the same rules (Pythia's error statistics beside its protocol) |
| `status = "none"` | stdout and stderr | the last line only |

- **stdout is never the status channel:** it may carry HepMC, and always carries chatter.
- **One reader thread per tool** reads both pipes, so a tool that prints fast never waits on a full pipe.
- **A filter rule never fails a run.** The exit code does.
- **Clean text:** every line is cleaned before it is matched, shown or written (`status.clean`): escape sequences, then control characters but tabs. A line a bare carriage return rewrote is saved only at its last state.

## `filters.toml`

For a tool that only prints. Each line is matched against the rules in order, and the first match wins. A folder's rules, or a user's via `filters = "<file>"`.

```toml
[[rule]]
match = '^Event (?P<done>\d+) \('     # a Python regex
emit  = "progress"

[[rule]]
match = '^Reading events from'
emit  = "phase"
phase = "analysing"                   # a fixed name; else the (?P<phase>…) group, else the match
```

| `emit` | Needs | Makes |
|---|---|---|
| `progress` | `(?P<done>…)`; optionally `total`, `elapsed`, `xsec`, `xsec_err` | a progress message; a line with no total takes the events the tool makes or reads |
| `xsec` | `(?P<xsec>…)`, optionally `xsec_err`, in pb | a σ message |
| `phase` | `phase = "…"`, or a `phase` group | a phase message |
| `warn`, `error` | | a log message with the line |
| `ignore` | | nothing, and stops the lines below from matching |
| `reason` | optionally `level` | what a failure is put down to: the last 5 kept, and a failed tool's message quotes the last |
| `fact` | optionally `xsec`, `xsec_err` | the line, kept with the attempt (the first 20) |
| `stat` | `(?P<count>…)`, optionally `what`, `level` | a row of a counts table kept with the attempt: Pythia's error statistics |
| `integration` | `(?P<xsec>…)`, optionally `xsec_err`, `phase` | a prepare step's σ as it integrates |

Any rule may also name a `phase`. A rule matches anywhere in a line unless it anchors itself with `^`: Sherpa says what matters mid-line, so its folder lists its own errors and its warnings that say "Error" before its general rules. Lines split on `\n` and `\r`, so a counter rewritten in place is read. A rule that stops matching costs a progress bar, not a result.

## What is kept

**Runtime state stays off disk**, but for the [run registry](live-runs.md).

- **A digest of a tool's output** (`Reader.write_digest`): in memory its first 100 lines, last 200, and every line a rule matched (at most 500), written to `records/…/logs/<point>/<tag>.log` however it ended. `--logs` also writes `<tag>.full.log` as it comes. A prepare step's are `<tag>.prepare.log`, `[prelim]`'s `prelim.log`.
- **History:** an attempt's start moves the last attempt's logs and cards to `logs/<point>/history/<n>/`. `[run] log`'s `digests` newest (9) keep digests and cards, its `full` newest (3) whole logs.

## The event stream

`events.py`. The executor, stages and CLI emit versioned events onto one bus: `run`; `point` (started, done, failed, stopped, skipped); `tool`, `exit`; a tool's `phase`, `progress`, `xsec`, `log`, its latest `line`; `step`; `note`, `say`. Listeners:

- **The view.**
- **The watch socket:** abstract Unix socket `@heimdall-watch-<pid>`, found in `/proc/net/unix`; where there are none (macOS), a file `<tmp>/heimdall-watch/heimdall-watch-<pid>`. A late watcher gets a snapshot, not the run's every event (`Hub.backlog`): a greeting, the run's own events (`run`, `step`, its last 50 `say`s: `Hub.SAYS`), one `snapshot` event (`ended`: a record an ended point, its ending event with `started`, by index; `run` when a sweep's run), each running point's events since it started, then each tool's latest progress and line; then live. What the hub keeps grows with points, not events, and a new run resets it. Only the same uid may connect (`SO_PEERCRED`; a 0700 folder on macOS). When the process ends each watcher gets what it has not been sent (for at most 2 s), so the verdict is never lost. A watcher 10,000 events behind gets `dropped` and the end of its stream. A name taken by another PID namespace gets a suffix.
- **The journal**, `records/…/<R>/status.jsonl`, only with `--journal`.
- **The run log**, `records/…/<R>/run.jsonl`, always, its last run only: every event but `line`, and `progress` at most once a minute (`RunLog.PROGRESS`). At a run's start the one before moves to `log/<t>.jsonl` beside it (`<t>` its first event's local time, `%Y%m%d-%H%M%S`, `-2`, `-3` when taken: `events.kept_before`), and `log/` keeps the newest `[run] log.runs` − 1 (5 by default, counting the run starting; 0 keeps every one); an older file of many runs moves whole. A run whose points all ended `done` or `skipped` is compacted at its `run finished` when `[run] log.compact` holds (the default): rewritten (a `.partial`, then `os.replace`) to its `run started`, a line a point (its ending event with `index`, `started` and `tools`, each exit's `tool`, `code`, `seconds`) and its `run finished`; a failed or stopped point, or no `run finished`, keeps every event. A failed write is passed over. `heimdall log` prints it through the plain view, a compacted one as `   <point>: <verdict> after <time> (<tool> <code> · …)` a point; `--run N` the Nth before the last (refused past what is kept, naming `[run] log.runs`). `heimdall watch --file` reads a `run.jsonl` from its first byte.
- **The registry's counts and progress:** `runs_recorder.Recorder`, at most every 2 s.

**A stage's steps.** The plot stage, its statistics and its report are handed a `progress.Reporter` in place of a bare `say` (called, it says a line). Each of its steps is a `step` event: `state` (`started`, `counted`, `ended`), `stage` (`plotting`, `reporting`), `name`, `done`, `total`, `unit`, `extra`, `line`, `of` the Run. The steps are `plot (root)` (a page counted as Paint writes its line), `plot (mpl)` (a page as its outcome arrives), `stats` (counted as each bar graph is drawn: `bars.draw(…, counted=, phase=)` calls `counted(n)` after the n-th page with rows, then `phase("summary")`; its total is still the pages read, which have rows being known only once measured) and `report` (its figures as they are placed, then `pass 1 of 2`, `pass 2 of 2` as its phase). The pre and post stages count their tools: `post._run_stage` opens the stage's section (`── post · <Run>`) with the step `tools`, counted as each exits by a wrapping bus (`post._Counting`, after the exit event, never from a subscriber, since a bus holds its lock while its subscribers hear an event), and closes it `ok` or `FAILED`. `library.adopt` (`adopt`, by point), `library.verify` (`verify`, by entry) and `house_clean.clean_targets` (`scan`, by planned Run folder) take a `report=` too: with no bus they emit nothing, but `library adopt`, `library verify` and `clean` hand in `progress.counted()`, on a terminal one stderr line rewritten in place (`verify: 1,204/2,400 points`, at most every 0.1 s, cleared at the step's end), in a pipe or a log nothing. An `ended` step with no name ends the stage (`Reporter.close`, V347). With a bus, a step's last line goes into its event alone; without one it is printed, so no line is said twice (V348). A count heard after its step's or stage's end is passed over (V349). The run log keeps a step's start and end and its counts at most once a minute; the watch socket a step's latest count; the `Recorder` the entry's `stage` and `step`.

## The views

One reducer (`watch.State`) and a renderer on its own thread, the same in the run, in `heimdall watch` and over a journal.

- **Live view** (`rich`, on a terminal; `LiveView.render`): it fits its frame to the console's height, read at each refresh. Top to bottom: the summary line (`running R · done D/T · failed F · E ev/s`, `State.summary`: a point skipped as complete counts as done, a stopped or held one as neither; the rate is the running tools' added); a blank line; the running points in full (a heading, a line per tool, `pythia   ·    13:43 · generating ━━╺━━ 26.1k/100.0k 90/s`: its name left-aligned in a box whose right edge meets the time column, its ETA in that column, then phase, bar, count and rate (the rate's column left out where no tool shown has one); a tool's last warning or error under its row, `↳ …`) while they all fit, else stacked, the longest-running first, without notes or blank lines, then `… and N more`, and only when not one fits so, a point a line (its heading and its slowest tool's row); under 4 rows for points (`LiveView.FEWEST`), none; a blank line and the keys, always last. `rich.live.Live` crops what overflows, as a guard only. A heading is `point   34/2520 ·    38:05 · <name>`: the number padded to the total's digits, the time so far right-aligned in the column the tools' ETAs share (its hours once there are some), the name last. A rate is per second from 1/s, else per minute, else per hour (`watch_reducer.rate`: `18/min`, `4/h`); only no rate at all reads `0 ev/s`.
- **What ended before the view began** comes as grids. `State.apply` takes a `snapshot` as one `("ended", groups)` item, and gathers a run's skips until its first point starts or it ends; `watch_reducer.groups_of` sorts them in `GROUPS`' order (complete, held, done, failed, stopped), each `── <n> point(s) <group> (<hint>)` (`--rerun to run them again`; a held one's holder; `heimdall log <A>/<E>/<R>/<point> says why`), then `watch_reducer.grid(names, columns, width)`: rows of `columns` names joined by ` | `, cut with `…` to the console's width in the live view (a cell never under 8: fewer columns first), uncut in the plain view and a log. `columns` is `machine.toml`'s `[watch] columns` (1 to 12, 5 by default: `paths.watch_settings`), the machine's alone, read once by each view; another `[watch]` key is refused, naming the one meant. A point ending while the view is on keeps its block; a live point after the grids is numbered on from them.
- **Plain view** (`--plain`, or no terminal): progress every few seconds.
- **A view never blocks the run.** All printing goes through one thread, so a terminal that stops reading stops the display, not the supervision (V32).

Both print one block per finished point: a heading saying when it ended, then its results path; a failed block names the tool, its exit and the message.

A stage is a section of its own, `── plotting · <A>/<E>/<R>`, never counted among the points: a row a running step (its count, rate, its note under it), a finished step's row gone and its last line kept. The stage's end prints one block, `── plotting · <A>/<E>/<R> ── ok after 1min 12s at …` with its steps' last lines, live and plain alike; a stage that began no step closes saying nothing; a raise closes it `stopped` on Ctrl-C, else `FAILED`. A drawing that ends in a report is two stages, `plotting` closed before `reporting` begins (V350).
