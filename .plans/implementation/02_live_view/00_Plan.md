# Round 02: the live view and progress

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), file 04 (all), and the developer's additions of 2026-11-23 (P4–P7). Written 2026-11-16 against `fc70439`. **Approved:** 2026-11-16, with the second gate's recommendations ([the index](../00_Index.md)). Blocked by round 01, only because one round runs at a time: no file here is one that round 01 changes, but for `test_live.py` and `cli.py`'s watch command. 01's P4 rewrites `test_live.py`'s watch tests and the watch command's hints, and P4–P7 read both as 01 leaves them.

## The gate

Q4.1: the live view is fitted to the terminal, with the keys and a summary line always shown, the points shortened to one line each, then "… and N more". There is no file key, so no work-dir rewrite.

**The developer's additions (2026-11-23),** each answered in chat:

| # | Asked | Answered |
|---|---|---|
| D1 | How a watcher that attaches late learns which points ended | a snapshot the run's process keeps in memory, one state per point; no state file (runtime state stays off disk, 2026-10-03) |
| D2 | What a late watcher sees of them | not a block per point: grids |
| D3 | The grid | the names, five to a row, one grid per verdict (complete, done, failed, …), each with its count and hint |
| D4 | Where the grids show | for points that ended before the view started: a watch attaching, and a run's already-complete points at its start. Points ending while the view is on keep today's blocks |
| D5 | `run.jsonl`, appended forever | one file a run; the last N runs kept (`[run] log.runs`, default 5) |
| D6 | A clean run's log | compacted to one line per point (`[run] log.compact`, default true); a run with a failed or stopped point keeps every event |
| D7 | The run's default | a followed run is left running by Ctrl-C; `s` stops it |
| D8 | A worker's progress line | every 60 s, not 600 |

The grid's width is set in `machine.toml`'s `[watch] columns`, never in an errand file (the developer: "adjustable in Himinbjorg settings"). No key of a work dir's files changes name, so there is still no rewrite.

## Found while planning

- `LiveView.render` (`runner/watch.py:513`) draws every running point, with nothing bounding it by the console's height. `Live(…)` uses rich's default `vertical_overflow="ellipsis"` (`watch.py:449`). The audit's 4.1 measured 17, 33 and 121 rows for 4, 8 and 30 points on a 24-row console.
- `statstable.write_set` calls `counted(n)` in the loop that reads each page's numbers (`statstable.py:168-171`), then `module.draw(...)` (`:181`), and `bars.draw` loops over the pages (`plot/figures/bars.py:1026-1028`) and then the summary (`:1029`), with no callback. I-168 measured 317 s for the pages and 48 s for the summary.
- **A late watcher today** (D1–D4): `heimdall watch` reads no file. It connects to the run's socket, and the `Hub` sends every event of the run so far, kept in memory (`events.py:198`, `_kept`, `:264`), so each ended point is drawn again as a block, and each point skipped as complete as a line (`watch.py:177`). `_kept` grows with the run's events and is sent to each new watcher.
- **`run.jsonl` today** (D5, D6): appended run after run and never cut (`events.py:147`). `watch --file` reads it from its first byte on each attach (`last_run`, `:181`), and `heimdall log` prints it whole (`cli.py:3148`).
- **A followed run today** (D7): at a terminal, a run is already a worker that the terminal follows (`cli.live`, `cli.py:1228`), in a session of its own (`runs.py:659`), so closing the terminal leaves it. Only Ctrl-C stops it (`follow_worker`, `:1574`).
- A worker's plain view prints every `worker_every` seconds (600 by default, `paths.py:93`; `cli.py:1932`, `2335`). Whether it prints a step's count while that step runs is the audit's 4.4, plausible: P3.1 settles it with a test before anything is built.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the fitted frame](P1_frame.md) | 30 points render in 24 rows with the keys on the last row | round 01 | S |
| [P2 the counts](P2_counts.md) | the statistics count's last call comes after the last bar graph; the summary is a phase of its own; the named long steps count | P1 | S |
| [P3 the plain view](P3_plain.md) | a detached job's log shows a step's count at least every `worker_every` | P2 | XS |
| [P4 the snapshot](P4_snapshot.md) | a watcher of 1,000 ended points gets one `snapshot`; the hub keeps one state per point | P3 | M |
| [P5 the grids](P5_grids.md) | points ended before the view started print as grids by verdict; `[watch] columns` sets the width | P4 | S |
| [P6 the run log](P6_run_log.md) | `run.jsonl` holds one run, `log/` the last `runs`, and a clean run's is one line per point | P5 | S |
| [P7 the defaults](P7_defaults.md) | Ctrl-C leaves a followed run, `s` stops it; `worker_every` is 60; the live doc's last state | P6 | S |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with the live doc `docs/live/live-view.md` (`id: live-live-view`, `affects: watching, live-runs, events, outputs`, no `issue`), written in P1.2's commit and grown at each step. P6.1 changes `heimdall log`'s parser, so it regenerates (the index's [commands](../00_Index.md#the-regeneration-commands)).

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| Which points are shown when they do not fit | longest-running first | a stuck point is the one a user is looking for |
| A shortened point | one line: its name, its slowest tool's bar, its elapsed time | the bar is what the full block's rows are for |
| The summary line | `running R · done D/T · failed F · E ev/s`, always the first row | it holds what the hidden rows would have said in sum |
| Below how many rows the view stops drawing points | fewer than 4 rows left for points: only the summary and the keys | a frame that small has no room for one useful point |
| The statistics count's unit | one bar graph page drawn; the reading of the numbers is uncounted | the reading takes seconds, the bar graphs minutes (I-168) |
| `setup --example`'s first build (the audit's 4.3) | not in this round → [Postponed](Postponed.md) | it is a build, whose progress is the build's own log |
| The late watcher's source (D1) | the hub's snapshot: `_run`, `_running`, `_ended`, in place of `_kept` | memory by points, not events; no file, so 2026-10-03 stands |
| A snapshot's record of an ended point | its ending event as emitted, with `started` added | the view already reads that event; nothing new to keep in step |
| The groups' order | complete, held, done, failed, stopped | what needs nothing first, what needs a look last, nearest the live frame |
| A run's own skipped points | gathered until its first point starts, then one grid | they come all at once at the start; one line each is the clutter D3 removes |
| Where `columns` lives | `machine.toml` `[watch]` only, 1–12, default 5 | it is the terminal's, not the study's (the developer) |
| A narrow console | cells cut with `…`, never under 8 characters, columns lowered below that | a row never wraps |
| The old runs' files | `log/<first t>.jsonl` beside `run.jsonl` | the name sorts by time; `run.jsonl` keeps its place for `watch --file` and `heimdall log` |
| A record's appended `run.jsonl` from before | moves whole into `log/` at its next run | no work-dir rewrite |
| What a compacted log keeps | `run started`, each point's ending event with its tools' exits, `run finished` | what `heimdall log` needs to say what ran and how it ended |
| Ctrl-C when nothing follows the run (plain, piped, Slurm, tests) | it still stops the run | there is no follower to leave; a batch job must not end while its run goes on |
| `status.jsonl` (`--journal`) | unchanged, still appended → [Postponed](Postponed.md) | opt-in, and about ten test files read it |

## Always / Never

- **Always:** test the view by rendering into `rich.console.Console(width=100, height=24, file=io.StringIO())`, with a `watch.State` fed real event dicts.
- **Never:** change the bus's event shapes beyond the new `phase` value, the count calls and the `snapshot` event (P4.1); write a state file for a running point (D1); edit `~/Himinbjorg/machine.toml` (P5.3 reads it, `invariants.md`); draw a real bar graph in a fast test (pass a module fake of `bars`' real signature, as `write_set`'s `module=` allows).

## Progress

| Phase | Status |
|---|---|
| P1 | done 2026-11-25 (`9d04e42`: P1.1 and P1.2 in one commit) |
| P2 | done 2026-11-25 (`c347348`, `0a546e3`, `3f36b6b`) |
| P3 | done 2026-11-25 (P3.1: no change needed; P3.2 skipped) |
| P4 | done 2026-11-25 (`85393f5`, `51fbd5a`) |
| P5 | done 2026-11-25 (`6f33643`, `8c1e095`, `ee5a4cf`, `99171e5`) |
| P6 | done 2026-11-25 (`d93a9ce`, `326699a`, `4df3951`) |
| P7 | done 2026-11-25 (`f59f8ab`, `47ce1b0`, `e067504`, `7e1bec7`; the slow suite's fix `c11cf9d`) |

**Round 02 built 2026-11-25:** fast and slow suites green. Waiting for review by another session (stage 4), then its close.

## The ledger

| Audit finding | Step |
|---|---|
| 04 4.1 the view overflows | P1.1, P1.2 |
| 04 4.2 the statistics count | P2.1 |
| 04 4.3 other uncounted steps | P2.2; `setup --example` → [Postponed](Postponed.md) |
| 04 4.4 plain against live | P3.1 (and P3.2 if P3.1's test fails) |
| D1, D2 the late watcher's snapshot | P4.1, P4.2 |
| D3, D4 the grids, `[watch] columns` | P5.1, P5.2, P5.3 |
| D5 one file a run, the window | P6.1; `status.jsonl` → [Postponed](Postponed.md) |
| D6 a clean run's log compacted | P6.2 |
| D7 Ctrl-C leaves, `s` stops | P7.1 |
| D8 `worker_every` 60 | P7.2 |
| The live doc's last state (the round had no step for it) | P7.3 |
