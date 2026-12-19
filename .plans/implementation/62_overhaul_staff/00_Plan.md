# Round 62 · The staff, direct (design 31, round 2 of 5)

Stage 3, from [design 31](../../design_plans/31_overhaul/00_Plan.md) ([07](../../design_plans/31_overhaul/07_Phases.md) P5, P6, P8) and round 61's review (its defects first: RQ5 a). It builds on `overhaul` at round 61's end (`8ad17371`) in the worktree `~/Github/Heimdall-3`:
- the worker: the toolchain supervisor, running a task, its cost;
- the overseer's core and the foreman, over ZeroMQ, on one machine (direct: the overseer hosts `f00`);
- the `.state` snapshots, asks, and the end of a launch;
- progress, rate and ETA;
- the initiator's steps 7 and 8, and an entry to run it all;
- the Demo end to end, then ⏸ M1 on a copy of a real study's work dir.

Slurm, the watcher and the app are round 63's.

**Status: written 2026-12-19; its gate answered 2026-12-19 (every question (a), A13–A15 stand). Nothing built.** It runs on the developer's order.

The phase files hold each step: [P0 the review's defects](P0_review.md), [P5 the worker](P5_worker.md), [P6 the overseer and foreman](P6_staff.md), [P8 progress and ETA](P8_progress.md), [PM1 the milestone](PM1_milestone.md). Steps keep 07's ids where they are 07's step. A step re-cut here has a new id, and this round's files hold it, not 07.

## The gate

**Binding, from round 61's gate** (answered 2026-12-19; its § The answers): rounds 61–65 run with implementation autonomy (RQ4 a), and each round is reviewed by a fresh session before the next (RQ5 a). M1 runs on a copy of the work dir the developer named, one of its Pythia errands (RQ6 a). From design 31: D1–D7 and the invariants. No identity or seed changes. Nothing is rebuilt. No work dir is written but the scratch copy. Nothing is pushed. `tests/reference/` stays untouched. The machine goes light, and runs at most 5k events.

**Answered 2026-12-19: "Yes"**, so each (a) below, and the assumptions A13–A15 stand.

- **Q1 · How a worker runs its task.** Design 02 says everything a worker needs is in the `TaskSpec`. But today's point code works on a whole `PointPlan`: `execute_prelim.prepare` writes cards from it, `_settle` reads its steps' interfaces, `provenance()` reads the errand and configuration (`execute.py:521-598`). Rebuilding those from the spec alone would rewrite the code that makes products, and it would have no golden.
  - (a) **Recommended.** The worker plans its task's point as today's Slurm worker plans from its Run's snapshot (`cli.py:56-79`: `HEIMDALL_CONFIGS` at the snapshot, `into` the Run). It plans from the Run's `configs/` (R3: never the work dir's), once per worker life, cached by `configs_sha256`, and finds the unit by name. It refuses unless the unit's identity equals the spec's (cause `changed`, as today). Then it runs today's point code, copied into `core/execution/` and split at the commit, with round 61's capture in place of `status.Reader` and P5a's supervisor in place of `run_group`'s loop. The spec still carries what the staff and the watcher read: argv (shown), counts, weights, stall and timeout. Products equal `main`'s by construction, and P5b proves it.
  - (b) The worker runs from the spec alone, as 02 says. Prepare, settle, the merge record and provenance are rewritten from spec fields, and the spec grows to carry them.
- **Q2 · The point folder (G14 a) and the plan golden.** G14 a makes `{out}` and the outcome one folder, `records/<R>/points/<p>/`, where today they are two: `records/<R>/logs/<p>/` and `records/<R>/points/<p>/` (`tools_point.py:151-154, 237-243`). The recorded argv names `{out}`'s place: `tests3/fixtures/plans.json` holds `…/logs/noct/to_rivet.hepmc` for `Decay/decay|costheta`. Moving the folder changes every such argv, but no identity (02 finding 8), since identity parts mask the Run's folders.
  - (a) **Recommended.** This round moves it (P5d). `test_plans` maps that one move explicitly, `records/<R>/logs/<p>` → `records/<R>/points/<p>`, before comparing argv. Identities and seeds are compared unmapped and must stay equal, and the identity golden is untouched. A difference in either stops the step (the stop rule).
  - (b) Today's two folders stay until round 65's rewrite. The new layout comes then.
- **Q3 · The run-level stages until round 64.** `stats`, `plot` and `report` move into the new tree in round 64, and today's code for them reads today's records (`points.json`, `config/`).
  - (a) **Recommended.** This round's `heimdall stage` runs `pack` alone. The new entry's default stages are `pre`, `points`, `combine` and `post`. A run naming `stats`, `plot` or `report` is refused at planning, naming round 64. For `post`, the overseer writes the points manifest before the post stage (02: `points.json`, which post tools are handed) through `core/primitives/manifest.py`, its writer only.
  - (b) `stats`, `plot` and `report` run through the old `heimdall` on a Run written in both layouts.
- **Q4 · Fixing round 61's review defects** (the review's verdict, in [P0](P0_review.md)). Each fix follows the design's own intent. A "yes" also accepts design 02's invariant line corrected as P0a says.
  - (a) **Recommended.** As P0 writes them:
    - a merge is ready at its point's quorum;
    - the live check comes before any write;
    - `[slurm.overseer] cpus` becomes a key with default 2, and the place rule becomes exactly "cores ≤ cpus − 1".
  - (b) Each brought back with its own options.

**Assumptions** (correct any):
- A13. The entry until round 63's CLI is `env/heimdall3`, a script in the worktree that runs `$PY3 -m core.cli` with `PYTHONPATH=framework3`. Its subcommands are `run`, `staff` and `stage`. `heimdall` on your `PATH` is untouched. Step 8 prints the Run and, with `--wait`, prints the overseer's state as plain lines until the end. Round 63's watcher replaces that.
- A14. `[runs]` gets design 04's keys in `framework3/schemas/defaults/runs.toml`, read over machine.toml's `[runs]`. Today's own `[runs]` keys (`live_every`, `heartbeat`, `stalled_after`; `launch.py:306`) are not refused. Each is ignored with a Notice `settings.retired`, so a machine.toml that sets them works with both trees until round 65. This PC's machine.toml has no `[runs]`.
- A15. P5a's OOM test needs a delegated cgroup v2. This PC's session scope has the `memory` controller (`/sys/fs/cgroup/…/app-…scope`), so the test runs it under `systemd-run --user --scope -p MemoryMax=…` where that works, and is skipped, saying why, where it does not. Nothing on the machine is configured for it.

## Found while planning

Read from the code on 2026-12-19, at `overhaul`'s `8ad17371`, and from round 61's review.

- **F1 · `-D errand.events=N` exists** (`tests/integration/test_modules_p4.py:34`). Round 61's gate answer to RQ6 said `heimdall run` has no events flag and that the copy's errand would be edited. That was wrong. M1 runs the copy unedited, with `-D errand.events=5000` given to the old run and to the new alike. Round 61's 00_Plan is history, so it is corrected here. **Corrected at PM1 (N33):** a configuration's own `events` beats `-D errand.events`, and a `-D cfgs.<key>.events` on an imported table replaces it whole, so M1 restates the table's `points` and `fixed` beside `events=5000`.
- **F2 · `finish_points` is new code.** No module has it today (G19 a). `core/execution/order.py` writes it from 01's rule: of the ready tasks that fit, a merge first, then the tasks of the point with the most shards done, then by cost, largest first.
- **F3 · The merge task is today's merged point run again.** `_run_point` of a plan with `shards` runs the merge groups and writes `merge.json` (`execute.py:578-586`). A merge task is that call, with its shards' `.complete` as its inputs.
- **F4 · Today's `[runs]`** (`launch.py:306`: `live_every`, `heartbeat`, `lost_after` 180, `stalled_after`) means other things than 04's `[runs]` (`lost_after` 60, beats, leases): A14.
- **F5 · The library entry's lock** is the `flock` `library.py` takes through the point's lock (`run_point`'s `PointLock`, `execute.py:495-503`). The worker's `Busy` is that acquire, non-blocking, failing.
- **F6 · `pidfd`** is in this Python (`os.pidfd_open`), and the kernel is Linux 7.0. `PR_SET_CHILD_SUBREAPER` goes through `ctypes` `prctl(36, 1)`.
- **F7 · Round 61's postponed items homed here:** the initiator's steps 7 and 8 (P6e); `heimdall stage pack` (P5b); `parallelism = "auto"` (`planning.py:9-10`): the foreman's slots replace it (P6b).

## The execution map

| Phase | Steps | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P0 the review's defects | P0a merge at quorum · P0b live check first · P0c the overseer's cpus | each defect's probe is a test, failing first, then green | Q4 | S×3 |
| P5 the worker | P5a supervisor · P5d the point folder · P5b the worker · P5c its cost | one point run by a worker equals `main`'s run of it | P0, Q1, Q2 | M, S, M, S |
| P6 overseer and foreman | P6a overseer core · P6b foreman and wire · P6c states, asks, end · P6e initiator 7–8 and the entry | fake workers, then real ones, over real sockets; a resume reruns nothing | P5b | M, M, S, S |
| P8 progress | P8a weights · P8b rate and ETA | 04's worked examples hold | P6a | S, S |
| P6d the Demo | end to end, direct | `main`'s identities and products; `kill -9` and resume lose nothing | P6e, P8b | M |
| End | main merged in; the suites; ⏸ M1 | the old fast and slow suites and `tests3`, each alone; M1's comparison | all | S |

**Order:** P0a → P0b → P0c → P5a → P5d → P5b → P5c → P6a → P8a → P8b → P6b → P6c → P6e → P6d → End → PM1 ⏸.

## How a step is done

Round 61's rule, here in full since its folder is gone (in git at round 61's close commit's parent, [Notes](../../Notes.md)):
- **Where:** code in the worktree `~/Github/Heimdall-3`, branch `overhaul`; the stack loaded by the worktree's `gjallarhorn.sh`, so `$HEIMDALL` is the worktree. This round's files and design 31 are edited in the main checkout (`~/Github/Heimdall/.plans/`) and committed there by path.
- **Names:** `PY3=~/Himinbjorg/venv3/bin/python`; `LIGHT="taskset -c 0-5 nice -n 10"`; `T3="$LIGHT $PY3 -m pytest -q"`. Run from the worktree's root, once `pgrep -af pytest` is empty.
- **A copied module:** `cp` the file, rewrite its import lines, change nothing else unless its new place forces it (a data path, a root found from `__file__`); record it in `COPIED.toml` in the same commit; its tests copied the same way into `tests3/`. A golden module (identity, serials, tools_argv, tools_cards, cards, sweep, config*, quantities, values) gets only those changes.
- **New code:** its test first, failing, then the code.
- **Checks:** a step runs its own check. A phase ends with `$T3 tests3` whole, `PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports`, and the diff below empty.
- **Commits:** one concern a commit, staged by path, never `-a` or `-A`, starting `Round 62 <step>:`, ending with the attribution line. Never pushed.
- **The live doc:** `docs/live/overhaul.md` (in the worktree), updated in the commit that changes what it says.
- **After each step:** a line in its phase file's log and in Progress: its commit, its check's count, anything off the plan. A decision made off the plan also goes in [Implementation_Notes](Implementation_Notes.md).
- **Main merged in:** at the round's start, if `main` moved, and at its end: `git merge main` into `overhaul`; `test_copies` names each copied source that changed, and the change is ported in the merge's commit.

Particular to this round:
- **A copied module** keeps round 61's rule (`COPIED.toml`, path changes only). A module this round copies and then *splits* (today's `execute.py`, `execute_prelim.py`, `point_live.py`'s parts the worker needs) is recorded with `split = true`: `test_copies` still names a changed source, and the port is done by hand.
- **Real processes, real sockets.** The staff's tests use real ZeroMQ sockets (`ipc://` in the test's scratch, `inproc://` within a process) and real child processes. A fake stands only for what this round does not build (Slurm), and it has the real type (the invariants).
- **Timing.** No test sleeps to wait for a state. It waits on the event, with a timeout of at most 30 s that fails the test naming what it waited for. Every interval a test needs short (`beat_max`, `lease`, `lost_after`) is set by the test through the settings, never patched.
- **The old tree is untouched** but by a merge from `main`: `git diff --stat 8ad17371 -- framework tests recipes` stays empty at each phase's end.

## The stop rule

As round 61's:
- **A check fails outside the step's scope:** an Implementation_Issues entry with its output; the step `blocked`, naming what it blocks; the round goes on.
- **A golden difference** (identity, seed, argv beyond Q2's one mapping, a refusal, the graph): the step and its dependants `blocked`, the first differing key reported. Never fixed by rewriting a golden file.
- **Anything that would need the developer** (a download, a write to the live base or to a work dir, a rebuild, an identity change): `blocked`, never done.
- **A test run that fails or is interrupted:** nothing restored. The state is written here.

## Decision log

| | Decision | Why |
|---|---|---|
| RD1 | The worker plans its unit from the Run's `configs/` and runs today's point code, split at the commit (Q1 a) | products equal `main`'s by construction; no ungolden rewrite of prepare, settle, provenance |
| RD2 | The point folder moves now, with `test_plans` mapping the one move (Q2 a) | the new staff writes Runs; a second layout change later would rewrite them twice |
| RD3 | `pack` is the one internal stage until round 64 (Q3 a) | stats, plot and report read today's records until their readers move |
| RD4 | P0's three fixes (Q4 a) | the review's proven defects are the next round's first step (RQ5 a) |
| RD5 | `inproc://` for `f00` and inline workers, `ipc://` in `<rundir>` for process workers, `tcp://` only from round 63 | 01 § The wire; direct runs never open a TCP port |
| RD6 | `order.py` writes `finish_points` (F2) | G19 a; no such code exists |
| RD7 | Retired `[runs]` keys are ignored with a Notice (A14) | both trees read one machine.toml until round 65 |

## Not yet specified

- Round 63: the Slurm submission (`overseer.sbatch`, foreman jobs, `singleton`), CurveZMQ on TCP, the watcher and app (A13's plain follow replaced), and `[slurm]`'s new keys (`advertise`, `port`, the `[slurm.overseer]` table P0c starts).
- Round 64: stats, plot and report as internal tasks (Q3), the plot checks before planning (round 61 Postponed).

## Always / Never

- **Always:** a test that fails first; golden green after every step that touches planning or the point folder; one writer a file; every number with its method; requests idempotent on `(task, fence)`; a lifecycle fact sent as a request, never only in a beat; go light; at most 5k events.
- **Never:** an identity or seed changed; an app, module program or Rivet plugin rebuilt (the scratch work's own builds, made by `framework/work.mk` in the test's scratch, are tests'); the live base or any of Himinbjorg's live files written; the original work dir written; anything pushed; `tests/reference/` or `tests/golden/` changed; a module of the new tree importing `runner`; a sleep standing for a wait in a test; `git clean -x`.

## Progress

- 2026-12-19: written, after round 61's review; Q1–Q4 open.
- 2026-12-19: gate answered, every question (a); A13–A15 stand. Runs on the developer's order.
- 2026-12-19: implementing. P0a–P0c done (phase end: tests3 715 passed), P5a, P5d, P5b, P5c done (phase end: tests3 738 passed), P6a, P8a, P8b done (phase end: tests3 791 passed), P6b, P6c done (tests3 832 passed), P6e, P6d done (phase end: tests3 838 passed, slow 4 passed). The round's end (9b403ddc): old fast 18 failed / 5204 passed / 6 skipped and old slow 13 / 160, both round 61's baseline and main's own; tests3 838 passed, 4 skipped; tests3 -m slow 4 passed. Next PM1.
- 2026-12-19: PM1 done (overhaul 11be8398): M1's two runs, 2 points at 5,000 events each, compare equal (identities, seeds, verdicts, 4 of 4 products). The copy, both runs, `compare.txt` and `m1/README` (the study, its configuration, the commands to run it yourself) are in `~/Himinbjorg/forge/scratch/v3/m1/`. `products()` keyed by file name, comparing one library entry of several; fixed, and its four tests hold (15 fast, the Demo's 4). Notes N33, issue I5. **⏸ M1: the round stops here.**

## The ledger

Every item of 07's P5, P6 and P8, of 01–04 that round 61 homed to round 62, and of round 61's review, each homed.

| Source | Item | Home |
|---|---|---|
| Round 61 review | R1 merge at quorum · R2 configs before the live check · R3 the overseer's cpus | P0a · P0b · P0c |
| Round 61 review | R4 `-D errand.events` · R5 `parallelism = "auto"` unhomed | F1, PM1 · F7, P6b |
| Round 61 Postponed | initiator steps 7–8 · `heimdall stage pack` · the plot checks · `pytest-textual-snapshot` · two tests waiting for modules | P6e · P5b · round 64 · round 63 · rounds 63, 64 |
| 07 P5a | supervisor, subreaper, pidfd, stall, timeout, OOM | P5a |
| 07 P5b | the worker under a fake foreman; products; `CommitDenied`; `Busy`; an internal task | P5b (P5d before it) |
| 07 P5c | a worker's RSS, process and inline; no heavy imports | P5c |
| 07 P6a | assignment (`finish_points`), leases, two-step commits, quorum and spares, Recovery | P6a |
| 07 P6b | `Hello`/`Welcome`, padded ids, process and inline workers, a successor overseer | P6b |
| 07 P6c | `.state`, asks, stop and resume, the last view | P6c |
| 07 P6d | the Demo direct; `kill -9` and resume; ARCHIVE packs | P6d |
| 07 M1 | a real direct study on a copy | PM1 ⏸ |
| 07 P8a, P8b | progress and weights; rate and ETA | P8a, P8b |
| 01 | overseer (start, assign, commit, asks, publish, end); foreman (join, spawn, broker, aggregate, lose the overseer); worker (1–7); the wire; leases and fences; failure modes but Slurm's | P6a, P6b, P5b, P6c |
| 01 | binds and advertises, foremen submitted, walltime, CurveZMQ, `sacct` | round 63 |
| 02 | Recovery 1–4; `live/endpoint`; `.state`; asks; `attempts.jsonl` `submitted` and `end`; the points manifest | P6a; P6b; P6c; P6c; P6e, P6c; P5b (Q3) |
| 03 | the staff's own streams (overseer, foremen, workers); `heimdall stage pack` | P6a–c; P5b |
| 04 | all | P8a, P8b; the beats: P6b |
