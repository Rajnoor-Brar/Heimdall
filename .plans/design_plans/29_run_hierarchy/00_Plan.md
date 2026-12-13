# Design 29 · A run as a tree: run manager, jobs, point workers, tools

Stage 2, for the developer. Source: the developer's order of 2026-12-13, "run heimdall runs -w 1 on hpc, see the outputs, look at the mess, and figure out a way to fix it", and the design talk that followed (2026-12-13/14). **Status: gate answered 2026-12-14, every answer the recommendation; awaiting approval.**

## What was seen (hpc, 2026-12-13; hpc's checkout `b5d8c250`, 75 commits behind `main`, whose files on this path differ by 16 lines of renames)

Job [1], one Run of 96 points (12 complete from the library), `workers-8` a Slurm array of 17 tasks × 5 points at once, then `finish` and `sync` (`afterany`). `heimdall runs -w 1`, piped, printed 5,743 lines in about five minutes:

1. **Every worker's start replayed:** 16 copies of the plan header, the library note and the complete grid (`cluster_watch.follow_submission`, `cluster_watch.py:205`, blanks only the second title).
2. **The array's sharing said as a conflict:** 129 "held (running in another session …)" grids and 88 "skipped" lines, each one a sibling task of the same job; `pid ? on ?` 78 times.
3. **Every running point, every 5 s:** piped, `watch.view` (`watch.py:488`) is `PlainView(every=5)`, 84 lines a block, 5,040 lines in all.
4. **A failed task as a count:** "1 FAILED", unnamed. Task 16 on n118 exited 2 in 9 s: "No Himinbjorg at /home/v25034/Himinbjorg … App_Pythia.exe is not built".
5. **Why:** `cluster.py:148` writes `export HIMINBJORG=` from `paths.himinbjorg()` (`paths.py:467`) unresolved (`/home/v25034/…`), every other path resolved (`/users/home/…`); n118 mounts only `/users/home` (`srun -w n118 ls /home/v25034`: no such file).
6. The developer then stopped the run (`heimdall runs -s`, 23:21:59): `cli_runs.stop_named` (`cli_runs.py:25`) → `cluster.cancel` (`cluster.py:760`), `scancel` of all three jobs at once, 90 points `stopped`.

## How it works today (read from `main`)

- **One worker, two launchers.** A local run is a worker process, `runs.spawn` (`runs.py:779`): `framework/bin/run … --worker <id>` in its own session, every stage in one process (`session.py:349`). A Slurm submission's tasks are the same `heimdall run <Run> --as-configured --stages points --plain` (`cluster.py:148-161`); `pre` and `finish` are other jobs; Slurm's dependencies order them (`cluster.py:539`). Nobody of Heimdall's manages the tasks.
- **The points:** every task walks every point in the same order (`execute.run_points`, `execute.py:121`), `parallelism` threads at once; a point runs under its `flock` (`record.PointLock`, `record.py:409`); a point another holds is skipped with an event (`execute.py:519-522`) and **never revisited**: a dead task's point stays undone until the Run is submitted again.
- **`pid ? on ?`:** `acquire` takes the `flock`, then empties the file and writes the holder (`record.py:416-424`); a reader in between finds it empty (`record.py:448`).
- **A point's tools:** each a process group (`execute.py:379`), a reader thread each (`status.py:152`) parsing progress into memory; every progress update is also an event (150 of a worker file's 347 lines).
- **The logs:** `run.jsonl` (`events.RunLog`, `events.py:242`), the run's events by one writer thread (`events.py:175`); a Slurm task's `events/<label>-<job>_<task>.jsonl` (`cluster_watch.worker_log`, `cluster_watch.py:39`); `points/<p>/attempts.jsonl`, a line an attempt; `logs/<p>/<tool>.log`; the registry entry `Himinbjorg/runs/<id>.json`.
- **Control and watching, locally:** stop is SIGINT to the worker (`cli_runs.stop_job`, `cli_runs.py:59`), pause SIGUSR1 (`:373`), `--jobs` a control file and SIGUSR2 (`:645-665`); the watch is the worker's socket (`events.Hub`, `events.py:399`, V72), with a backlog for a late watcher. On Slurm: no socket; `runs -w` replays the event files; stop is `scancel`.
- **Contradiction:** `cluster.py`'s docstring (`:6-8`) says "a task per point, `--points <name>`"; the scripts are N workers over the whole list (round 47).

## The design

### The tree: one for a local run and a Slurm submission

```
run manager          coordinates: starts each phase's jobs, decides who starts next from the jobs' own files
├─ pre job            (if any)                                       starts after: the launch
├─ points job(s)      1 locally by default, N array tasks on Slurm    after pre succeeded (afterok)
│  └─ point worker    a thread, holding its point's lock
│     └─ tool         a process group (pythia ─FIFO→ rivet …)
├─ finish job         combine, post, plot, stats                      after every points job ended, however (afterany)
└─ sync job           (if any)                                        after finish
```

- **Locally**, the run manager is today's worker process, made thin: it starts each phase's jobs as processes of their own and waits on them (`waitpid`). **On Slurm** no manager process exists: Slurm's dependencies start the phases. Either way, the run's state is read from the jobs' files, so one reader serves both.
- **Phase order cannot be broken by a death.** Each points job holds `points.lock` shared while it runs; the finish job takes it exclusive before it starts, which it gets only when every points job has ended (a dead process's lock is freed by the kernel). A finish started by hand, by a revived manager or by Slurm never overlaps a live points job. If the manager dies, its jobs go on (sessions of their own); `heimdall runs --resume` reads `launch.json` and starts the next phase.

### Who writes what: state goes up, asks come down, the proof stays at the leaves

| Level | File | Written by, how | Holds |
|---|---|---|---|
| run | `records/<A>/<E>/<R>/launches/<stamp>/launch.json` | the launch; the manager notes each phase's start | the phases, the jobs expected in each, the units and their events, the points complete at launch; the run's asks (stop, pause, jobs) |
| job | `launches/<stamp>/jobs/<id>/state.json` | that job alone, **overwritten** (temp, then rename), at each change and each heartbeat (10 s) | host, pid, attempt, stages, state (starting, running, draining, ended, verdict), heartbeat; the points it ran: done, failed, stopped; running, a line each (count, total, rate) |
| job | `jobs/<id>/ask.json` | `heimdall runs -s/--pause/--jobs` | an ask for this job alone |
| job | `jobs/<id>/events.jsonl` (+ `slurm.log` on Slurm) | that job, **appended** | its history; progress at most a line a minute a point |
| point | `points/<p>/live.json` | its point worker, **overwritten**, every 5 s; deleted at the point's end | holder, attempt, stage, each tool's phase, count, total, rate, ETA; the point's own: its slowest tool's |
| point | `points/<p>/attempts.jsonl` | its point worker, **appended**, a line an attempt (as today) | the attempt's verdict, cause, tools |
| tool | `logs/<p>/<tool>.log` | its reader thread (as today) | the tool's output |
| proof | `points/<p>/.complete`, `.lock` | as today | complete (with identity); who holds it |

- **The present is overwritten, the past appended.** Nobody reads a growing file to know the present.
- **One writer a file;** no file but the point's needs a lock. A state file is a view: it may lag or die with its writer; nothing decides from it alone. A point is complete by its marker only.
- **Asks down:** a job reads `launch.json`'s asks and its own `ask.json` at each heartbeat and passes them to its point workers. Locally a signal rings the bell at once; the file is the ask either way, so a Slurm task on another node hears it within a heartbeat.
- **A sibling's lock is no event:** a job passes over a point another job holds. "Skipped" means "complete when reached" only.
- **A second pass:** before a points job ends it goes back to the points it passed as held: one now free and not complete it runs, one still held it leaves. A dead job's point is run in the same launch.
- **The rate is the writer's,** over a sliding minute, by its own clock (nodes' clocks differ). A unit with no count (a merge, `yodamerge`, a pre or post tool) gives its phase only.

### What `heimdall runs -w` reads

Each refresh (2 s locally, 5 s over NFS): `launch.json`; each job's `state.json` when a `stat` says it changed; a running point's `live.json` only for a row it shows in detail; once a minute at most, the scheduler (a pid's `kill -0` locally, `squeue` on Slurm) for a job whose heartbeat is older than 3 minutes, then said **lost** with its points; once a failed point, the last line of its `attempts.jsonl` for its reason. Never an event file, `run.jsonl`, a tool log or history. A watch begun three hours in costs and shows what one begun at once does.

- **On a terminal**, fitted to it: a line for the run (phase, complete of total with those before, rate, ETA, Slurm's word), a line a job, the running points slowest first ("… and N more"), the ended points by verdict with each failure's reason.
- **Piped**, what changed since the last read ("point X done in 52m by task 3", "task 4 lost", "finish started") and a line a minute.
- **The totals:** events done = the complete units' events (by their markers) + the running points' counts (from the jobs' files); rate = the jobs' rates summed; ETA spread over the slots, the points not yet started waiting for one.
- `runs -w JOB/<point>`: that point's `live.json`, then its tool logs followed.
- A point whose `live.json` is not rewritten for 6 intervals while its job lives: **stalled** (a tool gone quiet), not lost.

### Also

- **D4** the Slurm script's paths resolved: `HIMINBJORG` and the `ROOTS` variables written as `work_root()` is.
- **D8** `cluster.py`'s docstring says what the array is.
- **Old records** (`cluster/<stamp>/`, `run.jsonl`, `events/`) are read as they are, never rewritten.

## The phases (a file each; vertical slices, the riskiest first)

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_point_state.md) | the point level: `live.json` written, removed at the end, the holder written before the lock is seen; progress in history a line a minute | a point run in a test leaves its `live.json` while running and none after; `attempts.jsonl` unchanged | — | M |
| [P2](P2_job_state.md) | the job level: `launches/<stamp>/`, `launch.json`, `jobs/<id>/state.json` with its heartbeat; a sibling's lock silent; the second pass | two points jobs over one Run in a test: each point run once, no held event, a job killed mid-point and its point run by the other | P1 | M |
| [P3](P3_watch.md) | `runs -w` reads the tree, locally and on Slurm; terminal and piped; lost and stalled | the watch of a test launch shows its jobs and points from state alone; piped, changes only | P2 | M |
| [P4](P4_phases.md) | phases as processes locally: the thin run manager, `points.lock`, `--resume` starting the next phase | a local run's pre, points and finish run as three processes; a finish started early waits on the lock | P2 | L → split at the round |
| [P5](P5_asks.md) | asks down: stop, pause, `--jobs` through `ask.json` and `launch.json`, a signal as the local bell; a Slurm stop clean first | a test's two jobs stop cleanly by an ask; `runs -s` on a submission asks, `scancel` only on the second or `--force` | P2 | M |
| [P6](P6_slurm_and_docs.md) | Slurm and the rest: D4, D8, a failed task named, old records read, the live doc | a script written under a symlinked `$HIMINBJORG` holds the real path; the fast suite, then the slow | P3, P4, P5 | S |

## The gate (asked and answered 2026-12-14: every answer the recommendation, as below)

1. `cluster/<stamp>/` becomes `launches/<stamp>/`, for every run; old `cluster/` folders read as they are. **Yes.**
2. A Slurm stop: a clean stop first (points end, partial outputs kept), naming what it stops, no y/n; `scancel` on a second `-s` or `--force`. **Yes.**
3. Local control: the ask file is the ask, a signal only its bell. **Yes.**
4. The worker's watch socket (V72) retired for watching: a local run is watched from its state files as a Slurm one is (the socket's backlog for a late watcher goes with it). **Yes.**
5. History: each job's `events.jsonl` (progress a line a minute a point); a Run's `run.jsonl` no longer written, old ones read by `heimdall log`. **Yes.**
6. A local run's points phase: one points job by default. **Yes.**
7. The intervals as keys with these defaults (`live_every` 5 s, `heartbeat` 10 s, `lost_after` 180 s, stalled after 6 intervals), in `machine.toml` `[runs]`, since a filesystem's speed is the machine's. **Yes.**
8. D4 (the script's paths resolved) now, in round 59, as a one-commit fix, not after this design. **Yes.**
9. Order: round 59 finishes first, then this design's rounds. **Yes.**

**Assumptions** (correct any): no identity or seed changes; no app rebuilt; hpc updated by the developer; the registry entry stays, pointing at its launch; old Runs keep working with `heimdall log` and `runs`; the work to resubmit job [1] is the developer's.

**Out of scope:** the points' physics; the library; preassigned shares; a daemon on the login node; the plot and stats stages' own drawing pool.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| How a points job takes work | first come, first served over the whole Run, by the point lock (as today) | a slow or dead job strands nothing; preassigned shares would |
| A local run | the same tree with one points job | one reader, one set of files; no special category (the developer) |
| A phase's start | a lock the jobs hold, not one the manager holds | a manager's death frees its lock and would start finish too early |
| State files | overwritten whole (temp, rename); history appended elsewhere | the present at a fixed cost; no growing file read for it (the developer) |
| The run's state | read from the jobs' files, never copied into a run file | a copy goes stale when its writer dies |
| Who computes a rate | the writer | the nodes' clocks differ |

## Not yet specified

- P4: whether the run manager is the typed command's own worker or a process of its own under it: settled at P4's pickup, by what `session_queue` (`session_queue.py:140-333`) needs to stay as it is.
- P3: the terminal view's exact layout: fog, drawn at the pickup against a real 17-task launch.

## Always / Never

- **Always:** old records read as they are; tests write only `forge/scratch/`; a test that fails on the old code first; the live doc in each commit that changes what a reader relies on.
- **Never:** an identity or seed changed; an app or plugin rebuilt; a work dir written outside a test's scratch; anything pushed; `tests/reference/` touched.

## Progress

| Phase | Status |
|---|---|
| Gate | answered 2026-12-14 |
| P1–P6 | not started |
