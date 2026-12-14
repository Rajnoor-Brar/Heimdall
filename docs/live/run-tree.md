---
id: live-run-tree
summary: a run as a tree (design 29, round 60): run manager, jobs, point workers, tools; state files overwritten, history appended; the watch reads state
affects: run-flow, live-runs, watching, slurm, outputs, views, events
issue: none
code: framework/runner/record.py, framework/runner/execute.py, framework/runner/point_live.py, framework/runner/launch.py, framework/runner/job_state.py, framework/runner/cluster.py, framework/runner/session.py
---

# A run as a tree (live)

## Now holds

- **A held point lock names its holder:** who holds a point's `.lock` is in `.lock.holder` beside it ({host, pid, since}), written whole and renamed in once the `flock` is had, and removed before it is let go. A reader that finds the lock held looks for the file, and the lock again, for up to 0.1 s; after that, what the lock file says (an older Heimdall wrote the holder there). A holder file a dead process left is read only while the lock is held. So no "pid ? on ?" (design 29 P1.1).
- **A running point's present is its `live.json`:** `points/<p>/live.json` in its records, beside `attempts.jsonl`, written whole every `[runs] live_every` seconds (5) by a thread of the point's own while it runs, and removed when it ends, before its attempt is recorded; a point that fails or is stopped leaves none. It holds the point, host, pid, attempt, since, at, its stage, each tool's phase, count, total, rate, time left and whether it runs, and the point's own: its slowest tool's (the most time left; a tool with no count gives its phase alone). A file that cannot be written is skipped; the run goes on (design 29 P1.2).
- **A point's history is sampled:** the run log keeps a tool's progress and running σ at most once a minute a tool of a point, the latest held one written before the tool's exit (as before; design 29 P1.3 asks no more).
- **A run is a launch:** each run of a Run, local or on Slurm, has `launches/<stamp>/` in the Run's records (a UTC stamp, `-2` after it when taken), its `launch.json` written by the launch: the scheduler (`local`, `slurm`), the config, configuration and --set's, `--rerun`, the work dir, Heimdall's commit, host, pid and start, `phases` (of `pre`, `points`, `finish`, `sync`) and `expected` (each phase's jobs by label and count: locally one each, `local` or the registry id; on Slurm a worker array's tasks), `points` (to run), `complete` (at launch), `units` (each its events), `spares`, and `asks` (empty until asks come). A run started with `HEIMDALL_LAUNCH` set joins that launch and begins none; every Slurm job's script sets it (design 29 P2.1).
- **A Slurm submission is a launch:** its folder is `launches/<stamp>/` (scripts, `logs/`, `events/`), its `jobs.toml` holding Slurm's own alone: `stamp`, `scheduler`, `state`, `forced`, `jobs` (the ids), `sbatch`, `sync`, `synced`; the rest is its `launch.json`. Every reader reads the two together. An older Heimdall's `cluster/<stamp>/`, whose `jobs.toml` holds everything, is read as it is and never rewritten: `heimdall runs`, `runs -s`, `runs -w`, `heimdall log <Run>/cluster/…` (or `/launches/…`) and the second-submission refusal find both.
- **A job's present is its `state.json`:** `launches/<stamp>/jobs/<id>/state.json`, written whole by that job alone at each start or end of one of its points and every `[runs] heartbeat` seconds (10). It holds `job`, host, pid, `attempt` (one more than the file it found: a Slurm requeue keeps the id), `stages`, `state` (`running`, then `ended`), `started`, `heartbeat` (when written), `verdict` (the run's, once said), the points by name in `done`, `failed`, `stopped` (stopped, requeued, or a spare's end) and `skipped`, and `running`: a line a point (point, since, attempt, its slowest tool, phase, count, total, rate, time left), from its `live.json`'s writer. The id: a Slurm worker's `<label>-<job>_<task>` (its event file's name), another Slurm job's `<phases>-<job>`, locally the registry id, `local` for a run typed in the terminal; `launch.json`'s `expected` names the same. A file that cannot be written is skipped (design 29 P2.2).
- **A sibling's lock is no event; a second pass:** a point's holder file also names the holder's launch. A point whose lock a job of the same launch holds is passed over saying nothing (no `skipped`, no "running in another session"); one another session holds is said as before. Once every unit has been tried and none runs, the job looks again, once, at those it passed: each now free and not complete it runs (under its lock, read again there), each still held it leaves. So a point of a job that died mid-point is run in the same launch, by a job that had not yet ended (design 29 P2.3).
- **`machine.toml` `[runs]`:** `live_every = 5`, `heartbeat = 10`, `lost_after = 180` (seconds), `stalled_after = 6` (a whole number of intervals). Each must be above 0; an unknown key is refused, naming the nearest; the stack's build knows the table. Read by `launch.runs_settings`; `live_every` and `heartbeat` are used yet.

## Stable pages need

- run-flow: the point lock and its holder file (with its launch); a running point's `live.json`; a sibling's lock silent, the second pass.
- environment: the `machine.toml` `[runs]` keys.
- slurm, outputs: a submission's folder `launches/<stamp>/`, its `launch.json` and what `jobs.toml` keeps; `cluster/<stamp>/` read as it is.
- run-flow: every run a launch; `HEIMDALL_LAUNCH`.
- outputs: `points/<p>/live.json` and `.lock.holder` in a point's records.
