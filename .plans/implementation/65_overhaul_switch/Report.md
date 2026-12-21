# Round 65 · Implementation report

**Status:** stopped at the developer’s request; P10e2 and stage 3 are incomplete. Code is committed at `63a9abc0`. Final whole fast passed (5670 passed, 6 skipped, 2109.32s); final whole slow was terminated before its summary (exit 143). Host guard confirmed zero pytest/scratch processes afterward. Scratch and logs are preserved. Review belongs to a different session.

## Built

The canonical `framework/` and `tests/` now hold the overhaul; main's implementation remains unchanged. The remaining offices, CLI, tools/build integration and old-test coverage are carried. The converter, formats input, physics references and existing goldens are preserved. Only external runner errors/formats/results aliases remain; parallelism is refused with replacement guidance. The switched CLI uses venv3 and the retained bootstrap until round 66. Stable prose is untouched; 85 code lists and generated docs/schema are current.

| Commit | Change |
|---|---|
| `f1ffff21` | Round 65 P0a: a sharded point's attempts are its merge's, as today's; its shards' tries stay in show's tries line (I-290) |
| `b7bba001` | Round 65 P0b: u-rec clean --yes takes a .partial left in a point's folder; a record folder or link is still asked for (I-291) |
| `90da8d27` | Round 65 P10d1: today's tests of stats, documents, the report's build and the engine's measure copied into tests3/ (20 files and the documents fixture), three tests' paths the new tree's |
| `f3423ecd` | Round 65 P10d2: the offices: site, workdirs, setup, doctor, the shell block and the configs listing into core/offices/, the terminal's colours into core/primitives/render.py, the work-dir template into standard/templates/ |
| `a0b31009` | Round 65 P10d3: the CLI as one tree, held to today's by its inventory |
| `acce087a` | Round 65 P10d3: the old CLI tests and round 64's plot cases on the new tree |
| `40037ff3` | Round 65 P10d3: overhaul-cli says where run's points run and which [heimdall] keys are preferences |
| `a4b6ce92` | Round 65 P10d3: a direct launch beside another live direct Run names it (Q4 a) |
| `689b51ad` | Round 65: test_foreman's restarted overseer is let end before it is signalled |
| `2ec6ed40` | Round 65 P10d4: standard/tools, make/ and bin/ beside the tree |
| `e8dab9a3` | Round 65 P10d5: a Run's inputs are read from configs/, where the initiator writes them (G14 a) |
| `1cda309e` | Round 65 P10d5: a Run of points and post without stats, plot or report gets its document task (V705) |
| `8a0b4431` | Round 65 P10d5: heimdall runs says a Run's mark beside it (V223) |
| `afa228a0` | Round 65 P10d5: a failed tool is asked again ([diagnose], V203) and its reason kept; Heimdall's own processes start with -P |
| `70453292` | Round 65 P10d5: the overseer: spares cancelled (design 31 · 01, dead poll removed), a direct Run's end notified (V76), --rerun's tasks not found done from an earlier launch |
| `3516119c` | Round 65 P10d5: a launch checks the disk floor (V443), removes an o's points, links the library's (V704), refuses a sweep naming G25 (V703); Slurm refuses threads = 0 and [slurm] image (L7) |
| `884bf1d2` | Round 65 P10d5: overhaul-cli says the launch's, the end's and a failure's behaviour (V703–V705) |
| `d8833ac3` | Round 65 P10d5: accept and complete log intensity names (V706) |
| `c7399bce` | Round 65 P10d5: render blank table lines with NO_COLOR and stabilise UI checks |
| `46764b7a` | Round 65 P10d5: keep UI fixtures from shadowing the root conftest |
| `62909ea7` | Round 65 P10d5: discard interrupted publishes after taking the overseer lock |
| `9e47b4cd` | Round 65 P10d5: port the shared test harness to the new staff and records |
| `933d89c9` | Round 65 P10d5: reuse each launch random seed when workers plan again |
| `bd464824` | Round 65 P10d5: measure record estimates for the point single folder (V707) |
| `1d5edf50` | Round 65 P10d5: preserve existing-only and fill-only library boundaries |
| `85689456` | Round 65 P10d5: complete the old-test ledger and port its retained cases |
| `6e608495` | Preserve Slurm submission reasons independently of path context |
| `18a669fa` | Round 65 P10d5: exercise the new CLI in copied subprocess checks |
| `8e8e4343` | Round 65 P10d5: discard a killed overseer snapshot under its lock |
| `eddfba41` | Round 65 P10d5: follow the launched attempt durable verdict |
| `70d9f624` | Round 65 P10e1: merge main before the switch |
| `1bdfed1b` | Round 65 P10e1: switch the canonical framework and tests |
| `92a24976` | Round 65 P10e2: merge main before the final suites |
| `ea904006` | Align Bash completion assertions with supported and retired CLI flags; 29 focused checks passed. |
| `8807d4c5` | Preserve supporting tests, use each actual checkout for comparisons and scan canonical drawing paths. |
| `a68cc107` | Change only the launcher in nine Slurm snapshots, preserving full script comparison. |
| `2a4450cb` | Retain diagnostic log origin and actual rerun exit metadata; Pythia diagnosis passes. |
| `35351975` | Last main checkpoint merged before the final gates; no further product changes. |
| `ef532d2a` | Check the generator launch’s canonical final summary, all four pages, their three curves and eight drawn files. |
| `71357135` | Mark the root form checker’s new refusal as an edited copy for future source ports. |

## Retired old test files (Q1)

Generated from `tests/LEDGER.toml`; case-level retirement and retained carriers remain there. These are whole-file retirements, not silently dropped coverage.

| Old file | What it held | Why retired |
|---|---|---|
| `tests/runner/test_detach.py` | the Ctrl-C ladder and SIGHUP of a run in its terminal, its detached worker, stop, and the watch's keys (V181, V183) | design 31 · 01: every launch is an overseer detached from the start, stopped and paused by asks (02 § Asks); the keys are the app's (06), tests/core/ui/test_watch.py and core/cli/test_runs_watch.py |
| `tests/runner/test_live.py` | live runs by index in the registry: runs -w -i N, --resume, --again, --jobs, the live and plain views of a run's bus | G25 (the registry, round 66's P12c) and design 31 · 06: a Run is named by its AER and followed through its .state files (core/watcher) |
| `tests/runner/test_queue.py` | run queues: --queued-to, a queue's order, dispatch and cancel, sweeps as chains | G25: the local queue is round 66's P12c, built after the merge; until then --queued-to is refused naming it (Q4 a) |
| `tests/runner/test_grand.py` | the grand queue (V486): run --queue, runs --queue-slots, --merge | G25: the local queue is round 66's P12c; run --queue is refused naming it (Q4 a) |
| `tests/runner/test_runs.py` | the run registry (V182): an entry a run in $HEIMDALL_RUNS, pruning, heimdall runs from it | G25: the registry is round 66's P12c; until then runs scans the known work dirs' records (core/watcher/runs.py, tests/core/watcher/test_runs_scan.py) |
| `tests/runner/test_launch.py` | design 29's launch: launches/<stamp>/launch.json, a run joining one, asks rung to its jobs, the run manager's phases | design 31 · 02: work.db and live/ replace design 29's launch, its asks are live/asks/ (§ Asks, tests/core/execution/test_asks.py) |
| `tests/runner/test_launch_read.py` | a launch read from its state files alone: its jobs, lost or silent, its running points, its totals | design 31 · 02 § .state snapshots: a Run is read from overseer.state and work.db (tests/core/watcher/test_watcher.py) |
| `tests/runner/test_launch_view.py` | heimdall runs -w on a launch: the frame fitted, piped changes, one point followed | design 31 · 06: the watch is the app's, and runs -w --plain prints the .state's changes (tests/core/ui/test_watch.py, core/cli/test_runs_watch.py) |
| `tests/runner/test_job_state.py` | design 29's job state: launches/<stamp>/jobs/<id>/state.json written at each change and beat | design 31 · 02 § .state snapshots: the overseer's and foremen's .state files replace a job's state.json |
| `tests/runner/test_point_live.py` | a point's live.json while it runs: its tools' phase, count, rate | design 31 · 01 § The worker: a task's progress is its worker's beat, held in overseer.state (tests/core/logging/test_progress.py) |
| `tests/runner/test_run_phases.py` | the run manager's chain of phase children, an error ending it with its code | design 31 · 01: no run manager; the overseer runs one graph of tasks (tests/core/execution/test_overseer.py) |
| `tests/runner/test_siblings.py` | two jobs of one launch over one Run passing over each other's points | design 31 · 01 § Leases and fences: one overseer a Run leases each task to one worker (tests/core/execution/test_workdb.py) |
| `tests/runner/test_stages.py` | runner/stages.py: a job's stages walked in order, each adapter one Outcome | design 31 · 01: a Run's stages are tasks of its graph in order (core/tools/graph.py, tests/core/tools/test_graph.py) |
| `tests/runner/test_pause.py` | a pause (SIGUSR1, p): running points end and no more start, a second discards them, a stop after it | design 31 · 02 § Asks: pause and stop are asks the overseer applies (tests/core/execution/test_asks.py, core/execution/test_overseer.py) |
| `tests/runner/test_force_jobs.py` | runs --jobs JOB M --force (V484): the points over M with least progress stopped and run again | design 31 · 02 § Asks: runs --jobs N sizes a Slurm Run's foremen; a task is never shed and rerun (02's tries and requeues, R4) |
| `tests/runner/test_stop_drawing.py` | a run's stop reaching its drawing through stages' Stopper: whole sets kept and stamped | design 31 · 01: a stop cancels the plot task, whose drawing keeps what it finished (the drawing's own stop, tests/painter/test_draw_pool.py) |
| `tests/runner/test_digests.py` | a tool's digest <tag>.log and a point's history/<n>/ of earlier attempts (V201) | design 31 · 03 § Capture: a tool's lines go to its logstream, its tail to <tool>.<fence>.log on a failure (tests/core/logging/test_capture.py) |
| `tests/runner/test_runlog.py` | a run's own account records/…/run.jsonl (V202) and heimdall log printing it | design 31 · 03: the Run's account is its logstreams and logs/attempts.jsonl (tests/core/logging/test_read.py, core/cli/test_readers_a.py) |
| `tests/runner/test_status.py` | the status fd protocol, the filter rules, the event bus and its listeners, heimdall runs -w (V72) | design 31 · 03 § Capture: the status pipe and the rules are Capture's (tests/core/logging/test_capture.py, test_filter_kinds.py); no event bus (01) |
| `tests/runner/test_sites.py` | sites driven from this client: machine.toml [sites], the twin made and sent to, run on a site | round 66: the sites' client moves into the new tree after the merge; `heimdall stage sync` refuses naming it (core/cli/stage.py) |
| `tests/runner/test_sync.py` | a Run pushed to an always-on client when it ends: [clients], [slurm] sync, the sync job | round 66: the sync stage moves into the new tree after the merge (core/cli/stage.py's LATER) |
| `tests/runner/test_slurm_views.py` | a Slurm submission in the usual views: its registry entry ended by the finish job, runs and log of it, scancel | design 31 · 01 and G25: a Slurm Run is an overseer job and its foremen, read from work.db like a direct one (tests/integration/test_slurm_emulated.py); no registry entry |
| `tests/runner/test_slurm_watch.py` | a Slurm submission watched from its login node: progress from markers and the workers' event files | design 31 · 02 § .state snapshots: a Slurm Run's progress is overseer.state, as a direct one's (tests/core/watcher/test_watcher.py) |
| `tests/runner/test_slurm_workers.py` | Slurm workers: the mix by the cap, a worker walking the shards another does not hold, spread, stop_before | design 31 · 01 § The foreman: foremen of sizes replace workers; the mix, stop_before and spread are tests/core/execution/test_slurm_scripts.py's |
| `tests/integration/test_detached_runs.py` | --detach and the run registry end to end: a detached run watched to its verdict, stop, --jobs, the watch's keys, queued runs, plot jobs | design 31 · 01: every launch is an overseer detached from the start, watched by its AER (06), stopped and paused by asks (02 § Asks, tests/core/cli/test_runs.py::test_pause_resume_and_stop_take_effect); the registry and the queue are G25's (round 66's P12c) |
| `tests/integration/test_gates_run_sweep.py` | the sweep of runs end to end (V38): the configurations one after another, a config error running nothing, Ctrl-C, a detached sweep as a queue | G25: running several configurations in turn is round 66's queue; until then a launch of a sweep is refused naming it (tests/core/cli/test_run_sweep.py) |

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
| `run` | `--restat` | until round 66: the late stages take no flags from a launch; heimdall u-res stats/plot take it |
| `run` | `--redraw` | until round 66: the late stages take no flags from a launch; heimdall u-res stats/plot take it |
| `run` | `--journal` | every event is in the Run's logstreams (design 31 · 03); heimdall log and runs -w read them |
| `run` | `--keep` | until round 66: the late stages take no flags from a launch; heimdall u-res stats/plot take it |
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

## Decisions and limits

[Implementation_Notes](Implementation_Notes.md) records the approved pre-switch three-case gate, retained bootstrap, G26 layout correction, failed-run diagnosis and the frozen-prose rulings. [Implementation_Issues](Implementation_Issues.md) retains exact failed-run evidence. No new user decision is required for the approved in-scope implementation. The separate reviewer should inspect the prior pooled-shard timeout, snapshot cleanup and durable-attempt waiter; the timeout passed subsequent complete pre-switch fast runs and was not given a speculative fix.

The unrestricted test lint has 35 inherited diagnostics, matched by code/message against pre-switch files; production Ruff passes. Stable scale prose deliberately retains an obsolete form with a live overlay and an explicit refusal check. Migration, queue/registry, base integration, stable-prose work and hpc drills remain in their planned later rounds; no live work dir, identity definition or seed hash definition was changed, no install/rebuild of live apps was run, nothing pushed.

## Final verification

At `35351975`, complete fast **5670 passed, 6 skipped, 161 deselected, 24 warnings in 2167.00s (36:06)**; host guard zero afterward and code tree clean. Complete slow at that commit: **1 failed, 160 passed, 5676 deselected, 23 warnings in 1567.97s (26:07)**. Its only failure was a retired stdout summary; `ef532d2a` fixes that assertion and strengthens real artifact checks (1 slow case passed in 79.59s). Both full gates remain pending at the final checkpoint. Drift rechecked at `35351975`: **82 pages**, exact output copied into [round 66 P12b](../66_overhaul_merge/P12_migration.md#round-65-input-for-p12b), from ignored `forge/scratch/drift-65.txt`. Canonical P10e1 focus: 1610 passed, 3 skipped in 28.44s; 3 import contracts kept; production Ruff and protected-byte checks passed. Last main merge `35351975`, copies 4 passed in 0.50s; import contracts 3 kept, 0 broken (284 files, 1194 dependencies).

## Separate-session review handoff

Review range: `efc49c70..35351975` on overhaul, from round 64's close through this round's final code state. Requirements: [00_Plan](00_Plan.md), its phase logs, [Implementation_Notes](Implementation_Notes.md) and [Implementation_Issues](Implementation_Issues.md), all in main’s checkout. Review the changed code and probes, with snapshot cleanup, attempt-bound waiting, the canonical switch and test coverage first. The review session reruns complete fast then slow alone, as docs/rules/work.md requires. No review verdict is claimed here.
