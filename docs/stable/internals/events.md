---
id: events
summary: how a tool's status reaches the views: pipes, filter rules, digests, the event stream and its listeners
code: framework/core/primitives/textlog.py, framework/core/logging/stream.py, framework/core/logging/catalogue.py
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

`events.py`. The executor, stages and CLI emit versioned events onto one bus: `run` (`run started` carries `point_events`, each point's events by name, which the view's time left reads); `point` (started, done, failed, stopped, skipped, and `requeued`, a point shed by `--jobs … --force`, which no reader takes as ended); `parallelism` (`forced` when it sheds); `tool`, `exit`; a tool's `phase`, `progress`, `xsec`, `log`, its latest `line`; `step`; `note`, `say`. Listeners:

- **The view.**
- **The watch socket:** abstract Unix socket `@heimdall-watch-<pid>`, found in `/proc/net/unix`, counted for a registry only when its greeting's `registry` (`paths.runs_folder()`, compared resolved) is this process's; a greeting with none counts only for the default registry (`house_status.live_runs`, V445); where there are none (macOS), a file `<tmp>/heimdall-watch/heimdall-watch-<pid>`. A late watcher gets a snapshot, not the run's every event (`Hub.backlog`): a greeting, the run's own events (`run`, `step`, its last 50 `say`s: `Hub.SAYS`), one `snapshot` event (`ended`: a record an ended point, its ending event with `started`, by index; `run` when a sweep's run), each running point's events since it started, then each tool's latest progress and line; then live. What the hub keeps grows with points, not events, and a new run resets it. Only the same uid may connect (`SO_PEERCRED`; a 0700 folder on macOS). When the process ends each watcher gets what it has not been sent (for at most 2 s), so the verdict is never lost. A watcher 10,000 events behind gets `dropped` and the end of its stream. A name taken by another PID namespace gets a suffix.
- **The journal**, `records/…/<R>/status.jsonl`, only with `--journal`: one run a file (V467). The run before is moved to `log/status-<t>.jsonl`, `[run] log.runs - 1` of them kept (`events.kept_before`, `kept_runs`, by prefix, so neither cuts an older `run.jsonl`'s `log/<t>.jsonl`); `watch --file` reads the one run a file holds, and a new journal at the same path from its start.
- **The run log**, a job's account, `records/…/<R>/launches/<stamp>/jobs/<id>/events.jsonl` ([run-tree](run-tree.md)), always: every event but `line`, and `progress` and a running `xsec` at most once a minute for each point and tool (`RunLog.PROGRESS`), the latest held one written before the tool's `exit`; a final `xsec` always. A job's file is its own and never moved; a Run keeps `[run] log.runs` local launches (5, counting the run starting; `launch.prune`), never removing one whose job is still heard, nor a Slurm launch. A job whose points all ended `done` or `skipped` is compacted at its `run finished` when `[run] log.compact` holds (the default), but a Slurm worker's: rewritten (a `.partial`, then `os.replace`) to its `run started`, a line a point (its ending event with `index`, `started` and `tools`, each exit's `tool`, `code`, `seconds`) and its `run finished`; a failed or stopped point, or no `run finished`, keeps every event. A failed write is passed over. `heimdall log` prints the latest launch's jobs' accounts through the plain view, each under its job's name, in the order they began, a compacted one as `   <point>: <verdict> after <time> (<tool> <code> · …)` a point; `--run N` the Nth launch before the latest, then an older Run's `run.jsonl` and `log/<t>.jsonl` (refused past what is kept, naming `[run] log.runs`). `heimdall runs -w --file` reads a job's `events.jsonl`, or an older `run.jsonl`, from its first byte.
- **The registry's counts and progress:** `runs_recorder.Recorder`, at most every 2 s.

**The contract.** `events.KINDS` names every kind and the fields it must carry beyond the envelope; `Bus.emit` checks each emit against it under `$HEIMDALL_CHECK_EVENTS` (the tests set it), raising `ValueError` naming the kind and the fields missing. A tool's own status line is passed on unchecked (`events.foreign`). The journal, the run log and the hub write each event with `fileio.encode`, so a `Path` reaches a file or a watcher as text; the hub's thread ends a watcher on any error, never the run, and says so (`Hub.tell`). `watch` and `heimdall log` show an event of a newer stream (`v` above `events.VERSION`) as far as they understand it, saying so once.

**A stream grows with points, not events.** The hub keeps a running point's `xsec`, `progress` and `line` as their latest, and its `log` events once for each distinct `(tool, level, msg)`, at most `events.SIGNALS` (50) (`Hub._keep`).

The reader (`status.Reader._emit`) puts a `log` message on the bus the first time its key is seen (its level and its text with each run of digits as `#`, `status.said_key`) and past `SIGNALS` keys a level's messages are counted, not said; the point's ending event carries what the bus was not told as `repeats`, `{level: {tool: {message: count}}}`, from which the view sets its block's counts.

A `heartbeat` moves the tool's state (`last_activity`, for the stall detector) and goes on no bus, so no watcher, run log or journal sees one. A status line cut by a full pipe is read again from its last `{"t": `, and each lost line is counted as the tool's `status_lines_lost`, which reaches the attempt and `provenance.json`'s result, outside the identity.

**A stage's steps.** The plot stage, its statistics and its report are handed a `progress.Reporter` in place of a bare `say` (called, it says a line). Each of its steps is a `step` event: `state` (`started`, `counted`, `ended`), `stage` (`plotting`, `reporting`), `name`, `done`, `total`, `unit`, `extra`, `line`, `of` the Run.

The steps are `draw` (a drawing pass's jobs, its unit `job`, its note by kind (`pages 212/340 · 4 failed`), counting the jobs a job's `after` adds; in a section of its own, `drawing`), `stats` (counted by sets) and `report` (its figures as they are placed, then `pass 1 of 2`, `pass 2 of 2` as its phase).

The pre and post stages count their tools: `post._run_stage` opens the stage's section (`── post · <Run>`) with the step `tools`, counted as each exits by a wrapping bus (`post._Counting`, after the exit event, never from a subscriber, since a bus holds its lock while its subscribers hear an event), and closes it `ok` or `FAILED`.

`library.adopt` (`adopt`, by point), `library.verify` (`verify`, by entry) and `house_clean.clean_targets` (`scan`, by planned Run folder) take a `report=` too: with no bus they emit nothing, but `library adopt`, `library verify` and `clean` hand in `progress.counted()`, on a terminal one stderr line rewritten in place (`verify: 1,204/2,400 points`, at most every 0.1 s, cleared at the step's end), in a pipe or a log nothing.

An `ended` step with no name ends the stage (`Reporter.close`, V347). With a bus, a step's last line goes into its event alone; without one it is printed, so no line is said twice (V348). A count heard after its step's or stage's end is passed over (V349).

The run log keeps a step's start and end and its counts at most once a minute; the watch socket a step's latest count; the `Recorder` the entry's `stage` and `step`.

## The views

How the run, `heimdall runs -w` and a journal show the stream: [views](views.md).
