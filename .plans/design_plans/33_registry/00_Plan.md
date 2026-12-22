# Design 33: the machine's launches, and the queue for its cores

Stage 2 of [work](../../../docs/rules/work.md). Source: design 31's G25, answered (a): the run registry "kept in concept, rewritten small", and a local queue of launches that waits on the cores an overseer holds. **Status: written 2026-12-22 (round 66, P12c); its gate, R1–R7, answered the same day, all (a). Nothing is built.** Built after round 67, on the developer's order.

## Context (read from `overhaul` at `e1fb47e7`, and measured)

- **Runs are found without a registry.** `core/watcher/runs.py` walks `records/` of this work dir and of each one in `workdirs.toml` for `logs/attempts.jsonl`. On a copy of a real work dir (33 Runs, 105,000 files) that takes 0.25 s; reading the same 33 by name takes 2 ms. Not measured on a cluster's file system.
- **What the walk cannot tell:** a Run of a work dir nobody registered; which launch waits for which; which CPUs a launch holds.
- **Two direct launches share cores, and the same ones.** Each prints a Warning for the other (`run.beside_live`, `core/cli/run.py`). `[local] cores = 6` is "the first 6 usable CPUs" (`sizing.cpus`), so two such launches are both pinned to CPUs 0–5 while the rest idle.
- **A waiting launch already exists:** a `sweep_runs` chain (`core/execution/chain.py`). Its Runs are begun, each starts when the last ends, `runs -s` skips one before its turn, and `find.queued` tells a live chain from a dead one by its pid and start time.
- **Heimdall 2's queue** is about 1,900 lines (`runs.py`, `runs_recorder.py`, `jobqueue.py`, `session_queue.py`) and 597 entries in `<Himinbjorg>/runs/`. Most of its rules exist because an entry outlived its run: clean, forget, index, resume the queue.
- **29 flags are refused** for want of this plan (`INVENTORY.toml`, "not built yet"). Each is homed below.

## The design

**One file a launch, only while it lives.** `<Himinbjorg>/runs/launches/<run uuid>.<attempt>.json`, written by the launch, removed at its end. History stays in each Run's `logs/attempts.jsonl`, so nothing here needs cleaning.

```json
{"format": 1, "aer": "A/E/03_all", "record": "/…/records/A/E/03_all", "attempt": 2, "host": "…",
 "pid": 4711, "started": "…", "state": "waiting", "place": 3, "want": 6, "cpus": [], "after": ""}
```

- `state`: `waiting`, `held` or `running`. `want` is how many CPUs it asks for, `cpus` the ones it holds, `place` its order, `after` a launch it must follow.
- One writer: every change is made under one `flock` on `runs/launches/.lock`. A file whose pid and start time are gone is dead; the next process to take the lock removes it.
- Direct launches only. On Slurm the queue is Slurm's, and `--dependency` already orders a sweep.

**Taking a turn.** A launch waits in its own process, as a chain does, and looks every 2 s, under the lock. It starts when no `waiting` launch stands before it, its `after` has ended, and `want` CPUs are free: the usable ones less every running launch's `cpus`. It writes the CPUs it takes, and those become the overseer's affinity. A launch wanting more CPUs than the machine has is refused at once. No launch overtakes another, so a large one is never starved.

**What the user sees.** `heimdall runs` lists waiting launches with their place and what they wait for; the app's Runs tab shows the same. `runs -s` on a waiting one ends it unrun, as it does for a chain's.

## The gate

**Answered 2026-12-22:** R1 (a) · R2 (a) · R3 (a) · R4 (a) · R5 (a) · R6 (a) · R7 (a).

- **R1 · When a launch waits.**
  - (a) **Recommended.** Only when asked: `run --queue`, or `[local] queue = true` in `machine.toml` or a work dir (default `false`, in `run.toml`). Without it a launch starts at once, beside others, with today's Warning.
  - (b) Always, unless `--now`. Safer for the machine, but a command that used to start would sit still.
- **R2 · Which CPUs `cores = N` means.**
  - (a) **Recommended.** N free ones: those no running launch holds, then the lowest of the rest. A CPU list (`"0-5"`) stays exactly that. This holds with or without `--queue`, and ends the pinning of two launches to the same CPUs. No identity or seed reads it.
  - (b) The first N, as now; the queue then only counts.
- **R3 · The order.**
  - (a) **Recommended.** First come, first served, with two ways to change it: `run --queue --priority` and `runs --prioritise AER` put a launch first among the waiting. `run --queued-to AER` sets `after`: it follows that Run whatever cores are free.
  - (b) No `--queued-to`: only the order of arrival and `--priority`.
- **R4 · Holding.**
  - (a) **Recommended.** `runs --hold AER` keeps a waiting launch from its turn, and `runs --dispatch AER` starts one now, held or not, whatever is free. `runs -s --hold` is retired: a stopped Run's follower starts.
  - (b) Neither: stop it and launch it again.
- **R5 · After a reboot.**
  - (a) **Recommended.** Waiting launches are lost, `heimdall runs` says so (`stopped, chain gone`, as a chain's now), and `heimdall run A/E` launches each again. `--resume-queue` is retired.
  - (b) `runs --resume-queue` launches every lost waiting one again, in its order. It needs dead files kept, and so something to clean them.
- **R6 · `run --on SITE`.**
  - (a) **Recommended.** Built here, small: `site send`, then `heimdall run … --detach` in the twin, printing the Run's name and `heimdall site do SITE -- runs -w <AER>`. `--via` and `--overwrite-twin` pass to the send. No entry is written here: the Run is the site's, and is read as `<site>:A/E/R`.
  - (b) Retired: `site send` and `site do` are the two commands it saves.
- **R7 · Heimdall 2's 597 entries.**
  - (a) **Recommended.** Left where they are, read by nothing; you delete `runs/*.json` when Heimdall 2 is no longer run. The new files are in a folder of their own, so neither version sees the other's.
  - (b) A one-time script archives them. They name jobs, not Runs, and every Run's record already has its account.

## The refused flags, each homed

| Flag | Home |
|---|---|
| `run --queue`, `--priority`, `--queued-to` | built: R1, R3 |
| `run --on`, `--via`, `--overwrite-twin` | built: R6 |
| `runs --prioritise`, `--dispatch`, `--hold` | built: R3, R4 (`--hold` takes an AER) |
| `runs --state` | built: a filter on the listing, the launches' states among its words |
| `runs --queue-slots` | retired: the free CPUs decide, so `[local] cores` sets how many run side by side |
| `runs --merge` | retired: there is one queue |
| `runs --resume-queue` | retired: R5 |
| `runs --again`, `runs --queued-to`, `runs --priority` | retired: `heimdall run A/E` launches again, with the flags above |
| `runs --clean`, `--older`, `--all`, `--keep-logs`, `--plan`, `--yes` | retired: no entry outlives its launch |
| `runs --forget`, `--index` | retired: as above; the app acts on a Run picked from its list |
| `runs --plots`, `plot --detach`, `plot --worker`, `report --detach`, `report --worker` | retired: a drawing is a command in a terminal, and a detached launch draws its own Run at its plot stage |

`runs --cancel` keeps its meaning, a task of a Run; a waiting launch is ended with `runs -s`.

## Phases

| Phase | Builds | Verified when | Size |
|---|---|---|---|
| R-A | the launch files, the lock, dead ones removed; every direct launch writes one | two launches at once each see the other; a killed one's file goes at the next look | S |
| R-B | R2's free CPUs | two launches of `cores = 2` run on four different CPUs | S |
| R-C | the wait, `--queue`, `--priority`, `--queued-to`, hold and dispatch; a chain waits by the same code | three launches on a two-launch machine run in order; 20 started at once never hold one CPU twice | M |
| R-D | the listing, the app's tab, `--state` | a waiting launch reads the same in both | S |
| R-E | R6; the inventory's refusals removed or reworded; `run-queue` rewritten | the emulated site runs one; `heimdall docs --drift` empty | S |

## Assumptions (correct any)

- `<Himinbjorg>/runs/` is on a local disk wherever direct launches queue, so `flock` holds. On a cluster's shared one, two login nodes could queue on one folder: a launch counts only its own host's files.
- Several users do not share one Himinbjorg's queue.
- One sleeping Python process a waiting launch is acceptable, as it is for a chain. Its memory is not measured.

## Not yet specified

- Whether a waiting launch plans its points before its turn or at it. A chain plans first, so what was asked is what runs; an edit made while it waits then does not reach it. Kept so unless R-C finds a reason.

## Always / Never

- **Always:** the lock is held only to read and write the files, never while planning or starting.
- **Never:** a change to an identity or seed; a write to Heimdall 2's entries; a launch started by another's process; memory counted as if it were cores (the queue does not bound memory; `[local] workers` does, in part).

## Progress

Not started. The gate is answered (2026-12-22). Next: an implementation round, after round 67, on the developer's order.
