# Round 60 · A run as a tree (design 29)

Stage 3, from [design 29](../../design_plans/29_run_hierarchy/00_Plan.md), approved 2026-12-14 ("implement this"), its gate answered (every recommendation). Built after round 59, on the developer's order of 2026-12-14 ("move onto logging and job management stuff"). The design's phase files hold each step's acceptance, files and check; this file holds the order, what the pickup settled and the progress.

## Order

| Step | Design | What | Check |
|---|---|---|---|
| 1 | P1.1 | the holder written before the lock is seen | a two-thread race on one lock: never `pid ?` |
| 2 | P1.2 | a point's `live.json`, overwritten every `[runs] live_every`, gone at its end | a point run in a test: its file while running, none after; `attempts.jsonl` unchanged |
| 3 | P1.3 | progress in history at most a line a minute a point | the events of a point with a fast-printing fake tool |
| ⏸ | | P1 done: state written | |
| 4 | P2.1 | `launches/<stamp>/launch.json`, local and Slurm; `cluster/<stamp>/` read for old records | test_cluster*, test_session* |
| 5 | P2.2 | `jobs/<id>/state.json` and its heartbeat | `run_points` over fake units |
| 6 | P2.3 | a sibling's lock silent; the second pass | two real processes over one Run, one killed mid-point |
| ⏸ | | P2 done: the tree written | |
| 7 | P3.1 | the reader (`launch_read.py`): jobs, points, lost, stalled, totals | a hand-written launch folder |
| 8 | P3.2 | the views: terminal and piped; `runs -w JOB/<point>`; the socket's watch retired (gate 4) | test_watch*, test_cluster_watch*, test_runs* |
| ⏸ | | P3 done: the watch reads state | |
| 9 | P4.1 | `points.lock`: shared by points jobs, exclusive for finish | two real processes |
| 10 | P4.2 | the thin run manager | test_session*, test_queue*, the sweep gate |
| 11 | P4.3 | `--resume` starts the next phase | the manager killed between points and finish |
| 12 | P5.1 | ask files, a signal their bell | test_runs*, test_signals* |
| 13 | P5.2 | a Slurm stop clean first; `scancel` on the second or `--force` | test_cluster* -k stop |
| 14 | P6 | D4 checked, a failed task named, D8, `heimdall log` over a launch, the live doc | test_docs; the fast suite, then the slow |

Each ⏸ writes the state reached here and in the live doc, then goes on (the developer's order is the whole design).

## Settled at the pickup

- **The run manager is the worker** (design P4's open question): `runs.spawn`'s worker process stays the queue's unit (`session_queue.queue_run`, `follow_worker` and the registry hold its pid), and becomes thin: it starts each phase as a child `heimdall run <Run> --as-configured --stages …`, as a Slurm script does, and waits on it. The queue, `--detach` and `runs -s` keep their meaning.
- **The keys** (gate 7): `machine.toml` `[runs]`: `live_every = 5`, `heartbeat = 10`, `lost_after = 180`, `stalled_after = 6` (intervals); each a key with its default in the shipped settings ("by default" is a key).
- **History** (gate 5): a job's `events.jsonl`; `run.jsonl` no longer written; `heimdall log` reads both.

## Always / Never

- **Always:** old records read as they are; tests write only `forge/scratch/`; a test that fails on the old code first; the live doc `docs/live/run-tree.md` in each commit that changes what a reader relies on; go light.
- **Never:** an identity or seed changed; an app or plugin rebuilt; a work dir written; anything pushed; `tests/reference/` touched; High-Energy touched (the developer, 2026-12-14).

## Progress

- 2026-12-14: written.
- 2026-12-14, step 1 (`02103246`): the holder file `.lock.holder`; the race test finds no nameless read.
- 2026-12-14, step 2 (`528ce6ee`): `point_live.py`, a point's `live.json`; `[runs]` keys in `paths.runs_settings`; test_point_live (4).
- 2026-12-14, step 3: nothing to build. `events.RunLog` already writes a tool's progress and running σ at most once every 60 s (`[run] log.worker_every`) a (point, tool), its latest held one before the tool's exit, proven by test_runlog's two once-a-minute tests. The design said "a point"; the code's (point, tool) is kept: still bounded by tools, not lines, and no tool's count is lost. P2.2's `events.jsonl` is written through the same sampler.
- ⏸ P1 done (2026-12-14): a point's state is written (holder, `live.json`); its history sampled. Next: step 4, `launch.json`.
- 2026-12-14, step 4 (`11274fa1`): `launch.py`; every run a launch (`launches/<stamp>/launch.json`), a Slurm submission's folder there, its `jobs.toml` Slurm's own; `HEIMDALL_LAUNCH` joins. `launch.json`'s jobs are `expected` (its `jobs` would hide `jobs.toml`'s ids in the merged read). The fast suite (5123 passed) found step 2's misses: the stack's build refused `[runs]` (`3f1003b4`), `paths.py` past 800 lines (the `[runs]` keys moved to `launch.py`); a step is now checked by the fast suite before its commit when it touches what every run does.
- 2026-12-14, step 5 (`4e446839`): `job_state.py`, a job's `state.json`, a listener of its bus (execute unchanged), its heartbeat; the id `<label>-<job>_<task>`, `<phases>-<job>`, the registry id or `local`. Fast suite: 5128 passed, 1 failed not of this round (test_live's `runs --again id:9abc` meets a registry entry an earlier session left with the same tail; a task offered apart).
- 2026-12-14, step 6 (`c97d9aa5`): a holder file names its launch (`record.HOLDER_EXTRA`, set by the run); a sibling's lock gives `busy` and no event; `run_points` runs those passed, once, at the pass's end. test_siblings: two real processes, the first killed mid-point, the second runs its point. The prepare lock moved to `stopping.py` (execute.py past 800).
- ⏸ P2 done (2026-12-14): the tree is written (launch, jobs, points). Next: step 7, the reader `launch_read.py`.
- 2026-12-14, step 7 (`97b54683`): `launch_read.Reader`: jobs (lost: silent past `lost_after` and not known alive, asked once a minute), running points (stalled), the ended by verdict, reasons, totals; `cluster_watch.running_units` reads a launch's from it.
- 2026-12-14, step 8 (`1677db7c`): `launch_view`: the terminal's frame, piped changes, the end; `runs -w <A>/<E>/<R>/<point>`. **Sequenced, not changed:** gate 4's retirement of the local socket watch moves to step 10. Until the run manager is thin, a local run is one process whose socket sees every point and carries the keys (p, s, d); retiring it before step 10 would lose them with nothing in their place. At step 10 the worker's socket no longer sees the points, and the local watch goes onto `launch_view` with the keys as asks (step 12). The terminal frame's layout is drawn from a hand-written launch; checked against a real 17-task one when the developer next runs on hpc.
- ⏸ P3 done (2026-12-14): a Slurm launch is watched from its state. Next: step 9, `points.lock`.
- 2026-12-14, step 9 (`6be7c913`): `launch.PhaseLock`, a launch's `points.lock`; a `stats` job started mid-points waits, said once. Fast suite 5142 passed.
- 2026-12-14, step 12 before 10 (`c85d5a37`): the asks (`launch.ask`, `asks_of`, `ring`; `Stopper.heed`; heard at each heartbeat). **Reordered:** a thin manager's child jobs hear no signal sent to the worker, so stop and pause would break between steps 10 and 12; P5 is blocked by P2 alone. Fast suite: 5144 passed, 1 failed not of this step: test_slurm_workers' six-shards test assumes one of two workers started together meets a held shard; under the suite's load one may find them all complete (it passes alone, 4 of 4).
- 2026-12-14, step 13 (`83c6cf52`): `cluster.stop`: a first `runs -s` on a launch asks and names what it stops; a second, `--force` or an older submission `scancel`s; a job heeds asks made before its start (`JobState.start`). Fast suite 5146 passed. Next: step 10, the thin run manager.
- 2026-12-14, step 14 taken in parts before 10 (the developer's "logging and job management" first; none of them needs the thin manager): a job in trouble named (P6.2, `460a651b`); D8, `cluster.py`'s docstring (`a8e63e0d`); D4 checked (round 59's test under a symlinked `$HIMINBJORG` passes); `test_slurm_watch`'s fixture made its work dir one (two tests passed only in the file's order). Gate 5 (`72559a85`): a job's account in its launch (`jobs/<id>/events.jsonl`), no `run.jsonl` written, `heimdall log` and `--run N` over launches, `[run] log runs` local launches kept (`launch.prune`). **A contradiction left for the crystallise:** stable docs (internals/events, run-flow, data-model, runs-listing, provenance, guide/outputs, decisions/cluster) still say a run writes `run.jsonl`; the live doc run-tree holds the new fact until then.
- **Step 10 brought back as a question** (2026-12-14), with what the pickup found: the worker now holds, in-process, the registry's recorder (verdicts, counts, progress for `heimdall runs`), the socket hub that `follow_worker` and `runs -w` read (65 tests in test_live, 64 in test_runs, 40 in test_queue, 23 in test_detach read its stream), the queue's turn (`wait_turn`, `wait_slot`) and the pause verdict. Children per phase move every one of these: the recorder must read the jobs' state (as `cluster.ended` does), the local watch must move onto `launch_view` (gate 4) at the same time or `p`, `s`, `d` are lost, and each phase child says its own `run started`/`finished`, so a watched local run's text changes. Two ways: **(a)** as designed, children and the watch onto state together (L, the four suites' expectations rewritten); **(b)** a relay first: each child's events piped to the manager's bus, so the hub, recorder and keys keep working unchanged, the watch's move (gate 4) after it as its own step. Recommended: (b), the same end in two green steps. Step 11 waits on it.
- Gate 5's fast suite: 5147 passed, 1 failed (round 47's worker-events test, asserting `events/`): rewritten to the account in the launch, its workers given `HEIMDALL_LAUNCH` as their scripts export it; test_slurm_workers 15 passed. Left of step 14: the slow suite, at the round's end.
- **Step 10, the developer's answer (2026-12-14): (b), a relay first.** Settled at its pickup, from the code:
  - **The manager** is the worker (`--worker`, one configuration): it plans, refuses, begins the launch (`entry` in launch.json, so `launch.of_entry` finds it), then starts each phase in order as a child, its own argv again with `--stages <the phase's>` and `HEIMDALL_PHASE` (JSON: phase, job `<phase>-<entry>`, the run's whole stages, whether it is the last, the carry before it), in a session of its own, its output the worker's log. pre afterok; points then finish whatever it did, but a halt (exit 6) or a death ends the chain. Exit: the last child's.
  - **The relay:** each child writes every event of its bus, a JSON line, to a pipe (`HEIMDALL_RELAY`); the manager hands each to its own bus unstamped (`Bus.forward`), so the hub, the recorder, the view and the journal hear the run as now. Only the first child's `run started` and the last child's `run finished` are passed on; a `parallelism` event sets the recorder's.
  - **One run's words across processes (the carry):** a child ends by writing `jobs/<id>/carry.json` (its verdict, done, lost, failed, the failures); the next starts from it, and each child knows the run's whole stages, so a pause's "not run: stats, plot", a points verdict with ", post failed" after it and the exit code are what one process gave. The child that ends the chain says the verdict and the failures; the others say nothing at their end.
  - **A child** has no entry, hub, view (the manager's prints), journal (the manager's) or notification; its account, `state.json` and locks are its own. Its signal handlers are a run's own; the manager passes SIGINT, SIGTERM, SIGHUP, SIGUSR1 and SIGUSR2 on to the running child (so the stop ladder, the pause and `--jobs` keep their meaning) and begins no phase after a stop or a pause. `--jobs` is applied by the child (its control thread reads the entry's control file).
  - Not managed: a worker of several configurations (in one process, as before).
  - Check: test_session*, test_queue*, test_live, test_runs, test_pause, test_detach, the sweep gate; a new test: a detached run's three phases, three processes, one verdict.
- 2026-12-14, step 10 (`bb11155c`), as (b): `run_phases.manage`, the relay, the carry; first `ad1ab148`, an ask and its signal counted once (step 12's miss: a first `runs -s` went hard at the next heartbeat). Fast suite 5156 passed. Next: step 11 (`--resume` starts the next phase), then gate 4 (the local watch onto the state files) as its own step.
