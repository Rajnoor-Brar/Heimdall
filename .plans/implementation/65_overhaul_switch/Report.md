# Round 65 · Implementation report

**Status:** in progress; final suite and drift evidence will replace this line at the implementation exit. Review belongs to a different session.

## Retired old test files (Q1)

Generated from the ledger; each decision and its retained carriers remain in `tests/LEDGER.toml` after the switch.

| Old file | What it held | Why retired |
|---|---|---|
| `tests/runner/test_detach.py` | the Ctrl-C ladder and SIGHUP of a run in its terminal, its detached worker, stop, and the watch's keys (V181, V183) | design 31 · 01: every launch is an overseer detached from the start, stopped and paused by asks (02 § Asks); the keys are the app's (06), tests3/core/ui/test_watch.py and core/cli/test_runs_watch.py |
| `tests/runner/test_live.py` | live runs by index in the registry: runs -w -i N, --resume, --again, --jobs, the live and plain views of a run's bus | G25 (the registry, round 66's P12c) and design 31 · 06: a Run is named by its AER and followed through its .state files (core/watcher) |
| `tests/runner/test_queue.py` | run queues: --queued-to, a queue's order, dispatch and cancel, sweeps as chains | G25: the local queue is round 66's P12c, built after the merge; until then --queued-to is refused naming it (Q4 a) |
| `tests/runner/test_grand.py` | the grand queue (V486): run --queue, runs --queue-slots, --merge | G25: the local queue is round 66's P12c; run --queue is refused naming it (Q4 a) |
| `tests/runner/test_runs.py` | the run registry (V182): an entry a run in $HEIMDALL_RUNS, pruning, heimdall runs from it | G25: the registry is round 66's P12c; until then runs scans the known work dirs' records (core/watcher/runs.py, tests3/core/watcher/test_runs_scan.py) |
| `tests/runner/test_launch.py` | design 29's launch: launches/<stamp>/launch.json, a run joining one, asks rung to its jobs, the run manager's phases | design 31 · 02: work.db and live/ replace design 29's launch, its asks are live/asks/ (§ Asks, tests3/core/execution/test_asks.py) |
| `tests/runner/test_launch_read.py` | a launch read from its state files alone: its jobs, lost or silent, its running points, its totals | design 31 · 02 § .state snapshots: a Run is read from overseer.state and work.db (tests3/core/watcher/test_watcher.py) |
| `tests/runner/test_launch_view.py` | heimdall runs -w on a launch: the frame fitted, piped changes, one point followed | design 31 · 06: the watch is the app's, and runs -w --plain prints the .state's changes (tests3/core/ui/test_watch.py, core/cli/test_runs_watch.py) |
| `tests/runner/test_job_state.py` | design 29's job state: launches/<stamp>/jobs/<id>/state.json written at each change and beat | design 31 · 02 § .state snapshots: the overseer's and foremen's .state files replace a job's state.json |
| `tests/runner/test_point_live.py` | a point's live.json while it runs: its tools' phase, count, rate | design 31 · 01 § The worker: a task's progress is its worker's beat, held in overseer.state (tests3/core/logging/test_progress.py) |
| `tests/runner/test_run_phases.py` | the run manager's chain of phase children, an error ending it with its code | design 31 · 01: no run manager; the overseer runs one graph of tasks (tests3/core/execution/test_overseer.py) |
| `tests/runner/test_siblings.py` | two jobs of one launch over one Run passing over each other's points | design 31 · 01 § Leases and fences: one overseer a Run leases each task to one worker (tests3/core/execution/test_workdb.py) |
| `tests/runner/test_stages.py` | runner/stages.py: a job's stages walked in order, each adapter one Outcome | design 31 · 01: a Run's stages are tasks of its graph in order (core/tools/graph.py, tests3/core/tools/test_graph.py) |
| `tests/runner/test_pause.py` | a pause (SIGUSR1, p): running points end and no more start, a second discards them, a stop after it | design 31 · 02 § Asks: pause and stop are asks the overseer applies (tests3/core/execution/test_asks.py, core/execution/test_overseer.py) |
| `tests/runner/test_force_jobs.py` | runs --jobs JOB M --force (V484): the points over M with least progress stopped and run again | design 31 · 02 § Asks: runs --jobs N sizes a Slurm Run's foremen; a task is never shed and rerun (02's tries and requeues, R4) |
| `tests/runner/test_stop_drawing.py` | a run's stop reaching its drawing through stages' Stopper: whole sets kept and stamped | design 31 · 01: a stop cancels the plot task, whose drawing keeps what it finished (the drawing's own stop, tests3/painter/test_draw_pool.py) |
| `tests/runner/test_digests.py` | a tool's digest <tag>.log and a point's history/<n>/ of earlier attempts (V201) | design 31 · 03 § Capture: a tool's lines go to its logstream, its tail to <tool>.<fence>.log on a failure (tests3/core/logging/test_capture.py) |
| `tests/runner/test_runlog.py` | a run's own account records/…/run.jsonl (V202) and heimdall log printing it | design 31 · 03: the Run's account is its logstreams and logs/attempts.jsonl (tests3/core/logging/test_read.py, core/cli/test_readers_a.py) |
| `tests/runner/test_status.py` | the status fd protocol, the filter rules, the event bus and its listeners, heimdall runs -w (V72) | design 31 · 03 § Capture: the status pipe and the rules are Capture's (tests3/core/logging/test_capture.py, test_filter_kinds.py); no event bus (01) |
| `tests/runner/test_sites.py` | sites driven from this client: machine.toml [sites], the twin made and sent to, run on a site | round 66: the sites' client moves into the new tree after the merge; `heimdall stage sync` refuses naming it (core/cli/stage.py) |
| `tests/runner/test_sync.py` | a Run pushed to an always-on client when it ends: [clients], [slurm] sync, the sync job | round 66: the sync stage moves into the new tree after the merge (core/cli/stage.py's LATER) |
| `tests/runner/test_slurm_views.py` | a Slurm submission in the usual views: its registry entry ended by the finish job, runs and log of it, scancel | design 31 · 01 and G25: a Slurm Run is an overseer job and its foremen, read from work.db like a direct one (tests3/integration/test_slurm_emulated.py); no registry entry |
| `tests/runner/test_slurm_watch.py` | a Slurm submission watched from its login node: progress from markers and the workers' event files | design 31 · 02 § .state snapshots: a Slurm Run's progress is overseer.state, as a direct one's (tests3/core/watcher/test_watcher.py) |
| `tests/runner/test_slurm_workers.py` | Slurm workers: the mix by the cap, a worker walking the shards another does not hold, spread, stop_before | design 31 · 01 § The foreman: foremen of sizes replace workers; the mix, stop_before and spread are tests3/core/execution/test_slurm_scripts.py's |
| `tests/integration/test_detached_runs.py` | --detach and the run registry end to end: a detached run watched to its verdict, stop, --jobs, the watch's keys, queued runs, plot jobs | design 31 · 01: every launch is an overseer detached from the start, watched by its AER (06), stopped and paused by asks (02 § Asks, tests3/core/cli/test_runs.py::test_pause_resume_and_stop_take_effect); the registry and the queue are G25's (round 66's P12c) |
| `tests/integration/test_gates_run_sweep.py` | the sweep of runs end to end (V38): the configurations one after another, a config error running nothing, Ctrl-C, a detached sweep as a queue | G25: running several configurations in turn is round 66's queue; until then a launch of a sweep is refused naming it (tests3/core/cli/test_run_sweep.py) |

## Refused command flags (Q4)

Generated from `framework/core/cli/INVENTORY.toml`; all inventoried commands are carried. Renamed flags remain in that inventory.

| Command | Flag | Reason |
|---|---|---|
| `plot` | `--detach` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `plot` | `--worker` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `run` | `--worker` | a worker's own, gone with today's jobs; the staff take its place (design 31 · 01) |
| `run` | `--queued-to` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `run` | `--queue` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `run` | `--priority` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `run` | `--configured` | a worker's own, gone with today's jobs; the staff take its place (design 31 · 01) |
| `run` | `--serial-seen` | a worker's own, gone with today's jobs; the staff take its place (design 31 · 01) |
| `run` | `--as-configured` | a worker's own, gone with today's jobs; the staff take its place (design 31 · 01) |
| `run` | `--sweep-member` | a worker's own, gone with today's jobs; the staff take its place (design 31 · 01) |
| `run` | `--force` | a Slurm site's, round 66 |
| `run` | `--on` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `run` | `--via` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `run` | `--overwrite-twin` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `run` | `--rerun-since` | a worker's own, gone with today's jobs; the staff take its place (design 31 · 01) |
| `run` | `--restat` | until round 66 (I-297): the late stages take no flags from a launch; heimdall u-res stats/plot take it |
| `run` | `--redraw` | until round 66 (I-297): the late stages take no flags from a launch; heimdall u-res stats/plot take it |
| `run` | `--journal` | every event is in the Run's logstreams (design 31 · 03); heimdall log and runs -w read them |
| `run` | `--keep` | until round 66 (I-297): the late stages take no flags from a launch; heimdall u-res stats/plot take it |
| `runs` | `--forget` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--dispatch` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--prioritise` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--again` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--resume-queue` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--sync` | a Slurm site's, round 66 |
| `runs` | `--index` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--clean` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--queue-slots` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--merge` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--queued-to` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--priority` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--older` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--all` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--keep-logs` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--plan` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--yes` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--file` | every event is in the Run's logstreams (design 31 · 03); heimdall log and runs -w read them |
| `runs` | `--hold` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--state` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `runs` | `--plots` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `unify` | `--via` | unify reads the fetched copy in sites/<site>/ and reaches no site (round 64, V693) |
| `stats` | `--detach` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |
| `stats` | `--worker` | G25's, the machine's run registry and local queue (round 66's P12c, built after the merge; Q4 a) |

26 whole-file retirements; 43 refused command flags.

## Final verification

Pending P10d5 gates, P10e1 move, P10e2 and the round-end checks.
