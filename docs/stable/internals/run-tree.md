---
id: run-tree
summary: a run as a tree of state: its launch, a job's state.json and account, a point's live.json and lock holder; a launch read from its state, watched, its jobs in trouble
code: framework/core/execution/initiator.py, framework/core/execution/settings.py, framework/core/execution/workdb.py, framework/core/watcher/view.py, framework/core/watcher/record.py, framework/core/watcher/runs.py, framework/core/ui/printers/house.py, framework/core/ui/screens/runs.py, framework/core/tools/record.py, framework/core/execution/sizing.py, framework/core/execution/slurm.py
---

# A run as a tree

A run is a tree: a launch, its jobs (a run manager's phases, or a Slurm submission's jobs), each job's point workers, each point's tools. State goes up, overwritten in place; history is appended; asks come down ([run-control](run-control.md)). Design 29, round 60.

## A launch

Every run of a Run, local or on Slurm, is a launch: `records/<A>/<E>/<R>/launches/<stamp>/` (a UTC stamp, `-2` after it when taken). Its `launch.json` is written by the launch, or its manager, alone (`launch.begin`, `launch.note`):
- the scheduler (`local`, `slurm`), the config, configuration and `--set`s, `--rerun`, the work dir, Heimdall's commit, host, pid and start;
- `phases` (of `pre`, `points`, `finish`, `sync`) and `expected`, each phase's jobs by label and count: on Slurm a worker array's tasks; locally one a phase;
- `points` (to run), `complete` (at launch), `units` (each its events), `spares`;
- `asks`, empty until an ask comes; `entry`, a run manager's registry id (`launch.of_entry` finds a run's launch by it); `phase`, the one a manager last began.

A process started with `HEIMDALL_LAUNCH` set joins that launch and begins none: every Slurm job's script sets it, and so does a manager for its children and a resume.

A Slurm submission's folder is its launch: its scripts, `logs/`, and `jobs.toml`, which keeps Slurm's own alone (`stamp`, `scheduler`, `state`, `forced`, `jobs`, `sbatch`, `sync`, `synced`); every reader reads the two together. An older Heimdall's `cluster/<stamp>/`, its `jobs.toml` holding everything, is read as it is and never rewritten: `heimdall runs`, `runs -s`, `runs -w`, `heimdall log <Run>/cluster/…` and the second-submission refusal find both.

## A job's present: `state.json`

`launches/<stamp>/jobs/<id>/state.json` (`job_state.JobState`, a listener of the job's bus), written whole by that job alone at each start or end of one of its points and every `[runs] heartbeat` seconds. It holds `job`, host, pid, `attempt` (one more than the file it found, so a Slurm requeue keeps the id), `stages`, `state` (`running`, then `ended`), `started`, `heartbeat`, `verdict` (the run's, once said), the points by name in `done`, `failed`, `stopped` (stopped, requeued or a spare's end) and `skipped`, and `running`: a line a point (since, attempt, its slowest tool, phase, count, total, rate, time left) from its `live.json`'s writer. At each heartbeat the job also heeds its asks.

A job's id: a Slurm worker's `<label>-<job>_<task>`, another Slurm job's `<phases>-<job>`, a run manager's phase `<phase>-<entry id>`, and for an unmanaged local run its registry id, or `local` for one typed in the terminal. `expected` names the same.

## A point's present: `live.json` and the lock's holder

- **`points/<p>/live.json`** (`point_live`), in the point's records beside `attempts.jsonl`, is written whole every `[runs] live_every` seconds by a thread of the point's own while it runs, and removed when it ends, before its attempt is recorded. It holds the point, host, pid, attempt, since, at, its stage, and each tool's phase, count, total, rate, time left and whether it runs. The point's own figures are its slowest tool's (the most time left; a tool with no count gives its phase alone).
- **`.lock.holder`** beside a point's `.lock`: {host, pid, since, launch}, renamed in once the `flock` is had and removed before it is let go. A reader that finds the lock held looks for it, and the lock again, for up to 0.1 s; after that, what the lock file says (an older Heimdall wrote its holder there). A holder file a dead process left is read only while the lock is held.
- **A sibling's lock is no event:** a point a job of the same launch holds is passed over saying nothing; one another session holds is said, "running in another session". Once every unit has been tried, the job looks once more at those it passed: each now free and not complete it runs, under its lock. So a point of a job that died mid-point runs in the same launch.

A file of either kind that cannot be written is skipped: they are views, and the run goes on.

## A job's account

Every job writes its history in its launch: `jobs/<id>/events.jsonl` (the run log, [events](events.md): every event but a tool's lines, a tool's progress and running σ at most once a minute a tool of a point, compacted at a clean end but for a Slurm worker's). A Run's runs are its launches (`launch.accounts`):
- `heimdall log <A>/<E>/<R>` prints the latest launch's jobs' accounts, each under its job's name, in the order they began.
- `--run N` reads the Nth launch before it, then an older Run's `run.jsonl` and `log/`. An older submission's `events/` is read as before.
- `heimdall runs -w --file` follows a job's `events.jsonl`.

`[run] log runs` (5) is how many local launches a Run keeps (`launch.prune`): a new local run removes the oldest past it, but never one whose job is still heard, nor a Slurm launch.

## A launch read from its state

`launch_read.Reader(folder).read()` reads the launch's record, each job's `state.json` again only when a `stat` says it changed, the markers, and a running point's `live.json`'s time.
- **Lost:** a job `running` whose heartbeat is older than `lost_after` and whose process is not known alive, its points with it. Alive is asked at most once a minute a job: `kill -0` on its own host, unknown elsewhere (so lost by silence).
- **Stalled:** a running point whose `live.json` is older than `stalled_after` × `live_every` while its job lives.
- **Failed:** a job that ended with no verdict (its runner failed). **Unheard:** a log of a label the launch expects, `logs/<id>.log`, quiet past `lost_after` with no `state.json` (it died before its run began). Each job in trouble is named with its host and its log's last line ("job workers-4-102_16 lost on n118: slurmstepd: … TIME LIMIT …"). A job whose points failed but which ended with a verdict is not in trouble: its points are named.
- The ended points by verdict (`done`, `failed`, `stopped`; done in any job wins), a failed one's reason the last line of its `attempts.jsonl`, read once. Totals: points complete of those to run, and complete at launch; events of the complete units and the running counts; the rate summed; time left at it.

`heimdall runs <Run>`'s progress lines read a launch's running units from it; an older submission's come from its workers' event files.

## Watching a launch

`heimdall runs -w` on a Slurm launch reads its state (`launch_view`), every 5 s (2 s for a local launch):
- **On a terminal:** a frame fitted to it, drawn each read: the run's line (points, events, rate, time left, jobs by state, Slurm's word asked once a minute), a line a job, the running points slowest first ("… and N more"), the ended by verdict, each failure with its reason.
- **Piped or `--plain`:** what changed ("job w-1_2 lost on n1", "point a done (w-1_1)", "point b failed (w-1_1): pythia failed: exit code 2", "point d stalled (w-1_1): its tools quiet") and the run's line once a minute.
- It ends when the entry has, or, with none, when every job has and Slurm has none left. An older submission (no `launch.json`) keeps its own view.

`heimdall runs -w <A>/<E>/<R>/<point>`: that point's `live.json` a line when it changes, its tools' logs followed, its attempt's verdict at its end; one not running says so and names its last attempt.

A local run is watched from its worker's socket ([watching](../guide/watching.md)), which hears its phases through the relay ([run-control](run-control.md)).

## `machine.toml` `[runs]`

`live_every = 5`, `heartbeat = 10`, `lost_after = 180` (seconds), `stalled_after = 6` (a whole number of `live_every` intervals). Each must be above 0, and an unknown key is refused naming the nearest. Read by `launch.runs_settings`; a slower filesystem wants larger ones.
