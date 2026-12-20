# Round 63 · Slurm and the app (design 31, round 3 of 5)

Stage 3, from [design 31](../../design_plans/31_overhaul/00_Plan.md) ([07](../../design_plans/31_overhaul/07_Phases.md) P7a–c, P9a–c) and round 62's review (its defects first: RQ5 a). It builds on `overhaul` at round 62's close (`d35d41a8`) in the worktree `~/Github/Heimdall-3`:
- round 62's review defects, and its open issues the new staff needs closed;
- Slurm: the scripts and the submission, CurveZMQ, a lost foreman and walltime, all on an emulated Slurm on this PC;
- the watcher and the app: the view model, the Watch tab, the other tabs, the plain watch, `runs`' asks;
- then ⏸ M2: you use the app on a live run.

The real cluster (07 P7d's drills on `hpc`) is round 64's (L3 a). `stats`, `plot`, `report` and `sync` as internal stages are round 64's too.

**Status: written 2026-12-19; its gate answered 2026-12-19 (Q1–Q5 each (a), A16–A20 as written). Nothing built.** It runs on the developer's order.

The phase files hold each step: [P0 the review's defects](P0_review.md), [P7 Slurm](P7_slurm.md), [P9 the watcher and the app](P9_app.md), [PM2 the milestone](PM2_milestone.md). Steps keep 07's ids where they are 07's step. A step re-cut here has a new id, and this round's files hold it, not 07.

## The gate

**Binding, from round 61's gate** (answered 2026-12-19; in git at round 61's close commit's parent): rounds 61–65 run with implementation autonomy (RQ4 a), and each round is reviewed by a fresh session before the next (RQ5 a). M2 stays a stop (RQ7 a). The cluster drills are round 64's (L3 a). From design 31: D1–D7 and the invariants. No identity or seed changes. Nothing is rebuilt. No work dir is written but scratch copies. Nothing is pushed. `tests/reference/` stays untouched. The machine goes light, and runs at most 5k events.

**Answered 2026-12-19:** each (a); the assumptions stand. Q1 was answered "the plugin if it is better and battle-tested, else (a)". Checked the same day: it is battle-tested (Textual's own suite runs it, with pytest `^8.3.1`), but not better here. Its last release, 1.1.0 (2025-01-23), pins `syrupy==4.8.0`, which needs pytest below 9, and `venv3`'s pytest 9.1.1 is the base's (`recipes/devtools.txt`: the dev tools see the base's pytest). So it would need a second pytest for the app's tests alone, from a plugin with no release in nearly two years. Hence (a), and nothing is downloaded. The helper borrows the plugin's way: `run_test()` at a fixed size, `export_screenshot()`, the SVG compared as text, an update flag.

- **Q1 · Snapshot tests without `pytest-textual-snapshot`.** Round 61 left the plugin out of `venv3` because its release pins pytest below 9 (V624), and `venv3` has pytest 9.1.1. Textual 8.2.8 is there, with `App.run_test()` and `export_screenshot()`.
  - (a) **Recommended.** A small helper of our own, `tests3/core/ui/snap.py`: render a screen under `run_test()` at a fixed size and theme, export its SVG, and compare it with the file kept in `tests3/core/ui/snapshots/`. `--snap-update` rewrites a snapshot, and only on the developer's word, as a golden. Nothing is downloaded.
  - (b) Download the plugin into a second venv with pytest 8 for the UI tests alone.
- **Q2 · An idle foreman's cores on Slurm** (round 62's N23). An idle foreman offers itself whole (`WHOLE`, 2^20 cores), so a task needing more cores than the foreman has runs alone on it. That is today's direct runner's way, and it is right on a PC. On Slurm a foreman's cores are its job's allocation, so the same rule would put a 16-core task on a 4-core job.
  - (a) **Recommended.** Only `f00` on a direct run offers itself whole. A Slurm foreman offers its free cores, and a task larger than every `[slurm] sizes` entry is refused at planning, naming the task, its cores and the sizes. Today's sizing already makes the one size the costliest task's cores when `sizes` is unset (`cluster.py:250`), so only a size list you set smaller can be refused.
  - (b) Every foreman offers itself whole, as now.
- **Q3 · A suspect task's live holder may commit** (round 62's review, R1, in [P0a](P0_review.md)). The fix follows design 01's own words ("not yet free").
  - (a) **Recommended.** A `Commit`, `Failed`, `Cancelled` or `Requeue` with the live fence on a `suspect` task is proof its holder lives: the task goes `suspect → running` (cause `kept`), then the message is handled as for a running task.
  - (b) Brought back with its own options.
- **Q4 · `-D` into an imported table** (round 62's I5). `config_chain.apply_sets` (`config_chain.py:385`) writes each `-D` into the errand file before its imports are read. A `-D cfgs.<key>.events=5000` for a configuration whose table lives in an imported file makes a new table of that name, holding `events` alone, which shadows the imported one. M1's configuration became one point named `point`, with no word said. The stable guide says `-D` comes last, over everything a file gives (`docs/stable/guide/errand-file.md:81-83`), so the code is wrong and the doc right. The bug is the old tree's too; the copy is golden.
  - (a) **Recommended.** Fix it on `main` first, as its own small change: `-D` is applied after the imports are merged. A test on the fixture work fails first. It changes no identity or seed (the imported table's own points come back), and only a run that used such a `-D` plans differently, as it was meant to. Then `main` is merged into `overhaul` and the copy ported (P0c).
  - (b) Refuse such a `-D` naming the imported file, on both trees.
  - (c) Leave it to round 65's re-triage of the open issues.
- **Q5 · Where M2 runs.** The real cluster comes only in round 64 (L3 a: `overhaul` pushed as a branch, `venv3` on `hpc`).
  - (a) **Recommended.** On this PC: a direct run of M1's copy and an emulated-Slurm run of the Demo (PM2), each live for you to watch in the app. The app on `hpc` comes with round 64's drills.
  - (b) M2 waits for round 64's push to `hpc`, and round 63 ends without it.

**Asked after, answered 2026-12-20:** V663 (a foreman's workers: `parallelism` direct only, today's `slots` on Slurm); L1 a (`[local]` with `workers`, `cores`, `nice`); L2 a (`parallelism` read as `[local] workers` with a Notice until the switch, then refused). Built in [P0d](P0_review.md). Per-tool threads are design 32's, not this round's.

**Assumptions** (correct any):
- A16. Until round 64's switch, the app is `env/heimdall3` (no argument: Runs; `runs -w [AER]`: Watch). `heimdall` on your `PATH` stays today's, and so does its `runs`.
- A17. The machine's run registry (G25) is planned only in round 65 (07 P12c). Until then the Runs tab scans the registered work dirs (`workdirs.toml`, read only) for `records/**/logs/attempts.jsonl`. The new staff write nothing to `runs/`.
- A18. The `sync` stage (`[slurm] sync`) moves with `stats`, `plot` and `report` in round 64.
- A19. Nothing in this round touches a real Slurm. `sbatch`, `squeue`, `sacct` and `scancel` are emulated on this PC. The probe's node checks are tested with fakes here and run on `hpc` in round 64.
- A20. Round 62's I4 (I-279) is built here (P0b): machine.toml's `[runs]` is read over `schemas/defaults/runs.toml`, and today's own `[runs]` keys are ignored with a Notice `settings.retired`, as A14 said.

## Found while planning

Read from the code on 2026-12-19, at `overhaul`'s `11be8398`, and from round 62's review.

- **F1 · The keys exist and nothing reads them.** `initiator.write_keys` (`initiator.py:335`) makes `run/keys/` at step 6 since round 61. The overseer binds only `ipc://` and `inproc://`. P7b makes them used.
- **F2 · `run` has no `--with slurm` yet** (`core/cli/run.py:22-32`); `initiate` takes `slurm=` and `scheduler=` (`initiator.py:64`). P7a adds the option.
- **F3 · Walltime is `SIGUSR1` today, not `USR2`.** `cluster.py:481` asks `--signal=B:USR1@<stop_before>`, and `[slurm] stop_before`'s own text says SIGUSR1 (`run.toml:1988`). Design 01 § The foreman says USR2. The key's documented behaviour stands, and 01 is corrected in P7c's commit.
- **F4 · The prototype's state model is its own.** `~/Sandbox/heimdall_state/` (models, loader, simulation) predates design 02's `.state`. Its widgets and styles are carried; its model is replaced by P9a's view over round 62's structs (`core/logging/state.py`).
- **F5 · Textual, Rich and CurveZMQ are in `venv3`:** textual 8.2.8, rich 15.0.0, pyzmq 27.3 with `zmq.has("curve")` true (libzmq 4.3.5), `zmq.auth.asyncio.AsyncioAuthenticator` and Textual's Line API (`ScrollView`, `Strip`) import. Nothing is downloaded (Q1 a).
- **F6 · Today's Slurm tests fake Slurm** (`tests/integration/test_cluster_emulated.py`: an `sbatch` that runs each script here). P7e's emulation extends that pattern to `squeue`, `sacct`, `scancel` and `singleton`.
- **F7 · `core/ui/`, `core/watcher/` and `core/offices/` exist, empty** (round 61's skeleton), with their import ranks.

## The execution map

| Phase | Steps | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P0 the review's defects, the workers | P0a suspect commit · P0b `[runs]` from machine.toml · P0c `-D` after imports · P0d a foreman's workers and `[local]` | each defect's probe is a test, failing first, then green; 8 cores give 5 workers | Q3, Q4, V663, L1, L2 | S×3, M |
| P7 Slurm | P7a submission · P7b keys · P7c loss and walltime · P7e emulated end to end | scripts equal their fixtures; a keyless peer refused; a lost foreman's tasks back without a try; the Demo `done` on two foreman jobs | P0 | M, S, M, M |
| P9 the app | P9a view · P9b Watch · P9c tabs, plain watch, entry · P9d asks | snapshots equal; no arithmetic in the watcher; asks take effect | P0 (P9d: P7a) | S, M, M, S |
| End | main merged in; the suites; ⏸ M2 | the old fast and slow suites and `tests3`, each alone; two live runs ready | all | S |

**Order:** P0a → P0b → P0c → P0d → P7a → P7b → P7c → P9a → P9b → P9c → P9d → P7e → End → PM2 ⏸.

## How a step is done

Round 62's rule, held here in full:
- **Where:** code in the worktree `~/Github/Heimdall-3`, branch `overhaul`; the stack loaded by the worktree's `gjallarhorn.sh`, so `$HEIMDALL` is the worktree. This round's files and design 31 are edited in the main checkout (`~/Github/Heimdall/.plans/`) and committed there by path. P0c's fix is on `main` (Q4 a).
- **Names:** `PY3=~/Himinbjorg/venv3/bin/python`; `LIGHT="taskset -c 0-5 nice -n 10"`; `T3="$LIGHT $PY3 -m pytest -q"`. Run from the worktree's root, once `pgrep -af pytest` is empty.
- **A copied module:** `cp` the file, rewrite its import lines, change nothing else unless its new place forces it; record it in `COPIED.toml` in the same commit (`edited`, `split` as round 62 set them); its tests copied the same way into `tests3/`.
- **New code:** its test first, failing, then the code.
- **Checks:** a step runs its own check. A phase ends with `$T3 tests3` whole, `PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports`, and the old tree untouched but by merges from `main` (`git diff --stat d35d41a8 -- framework tests recipes`, read against the merges).
- **Commits:** one concern a commit, staged by path, never `-a` or `-A`, starting `Round 63 <step>:`, ending with the attribution line. Never pushed.
- **The live doc:** `docs/live/overhaul.md` (in the worktree), updated in the commit that changes what it says.
- **After each step:** a line in its phase file's log and in Progress: its commit, its check's count, anything off the plan. A decision made off the plan also goes in [Implementation_Notes](Implementation_Notes.md).
- **Main merged in:** at the round's start, if `main` moved, after P0c's fix, and at its end: `git merge main` into `overhaul`; `test_copies` names each copied source that changed, and the change is ported in the merge's commit.

Particular to this round:
- **Real sockets, emulated Slurm.** The staff's tests use real ZeroMQ sockets, `tcp://127.0.0.1` for Slurm's. Slurm's commands are fakes on `PATH` with the real commands' argv and output formats (the invariants: a fake has the real type).
- **Timing.** No test sleeps to wait for a state: it waits on the event, with a timeout of at most 30 s that names what it waited for. Every interval a test needs short is set through the settings.
- **The app's tests** run headless under `run_test()`, at fixed sizes and a fixed theme. A snapshot changes only with the step that changes the screen, and the commit says why.

## The stop rule

As round 62's:
- **A check fails outside the step's scope:** an Implementation_Issues entry with its output; the step `blocked`, naming what it blocks; the round goes on.
- **A golden difference** (identity, seed, argv, a refusal, the graph, a copied script's text): the step and its dependants `blocked`, the first differing key reported. Never fixed by rewriting a golden file.
- **Anything that would need the developer** (a download, a write to the live base or to a work dir, a rebuild, an identity change, a real `sbatch`): `blocked`, never done.
- **A test run that fails or is interrupted:** nothing restored. The state is written here.

## Decision log

| | Decision | Why |
|---|---|---|
| RD1 | Our own snapshot helper (Q1 a) | no download; pytest 9 kept |
| RD2 | Only a direct `f00` offers itself whole (Q2 a) | a Slurm job's cores are real |
| RD3 | A suspect task's live fence is proof its holder lives (Q3 a) | 01: suspect is "not yet free"; the SIGSTOP drill |
| RD4 | `-D` applied after imports, fixed on `main` first (Q4 a) | one bug, both trees; the copy stays golden |
| RD5 | M2 on this PC, direct and emulated Slurm (Q5 a) | the cluster needs round 64's push |
| RD6 | `B:USR1@stop_before` kept; design 01's USR2 corrected (F3) | the key's documented behaviour |
| RD7 | The Runs tab scans registered work dirs until the registry (A17) | G25 is planned in round 65 |
| RD8 | A foreman's workers are fixed: `[local] workers` direct, today's `slots` on Slurm (V663, P0d) | the developer's word, 2026-12-20; today's packing (5 on 8 CPUs, not 4) |
| RD9 | `[local]` with `workers`, `cores`, `nice`; `parallelism` its alias with a Notice until the switch (L1 a, L2 a) | the developer's word, 2026-12-20 |

## Not yet specified

- Round 64: the drills on `hpc` (L3), the probe run there, `stats`, `plot`, `report` and `sync` as internal stages, the readers moved, the switch.
- Round 65: the registry and local queue's plan (G25, 07 P12c), which replaces A17's scan.

## Always / Never

- **Always:** a test that fails first; golden green after every step that touches planning; one writer a file; every number with its method; requests idempotent on `(task, fence)`; the app reads files and writes asks, never a socket; go light; at most 5k events.
- **Never:** a real `sbatch`; a key's text in a log, `.state` or endpoint; arithmetic on a `.state` number in the watcher; an identity or seed changed; an app, module program or Rivet plugin rebuilt; the live base or any of Himinbjorg's live files written; the original work dir written; anything pushed; `tests/reference/` or `tests/golden/` changed; a module of the new tree importing `runner`; a sleep standing for a wait; `git clean -x`; a download.

## Progress

- 2026-12-19: written, after round 62's review; Q1–Q5 open.
- 2026-12-19: the gate answered, each (a); Q1 checked: our own snapshot helper (the plugin needs pytest below 9).
- 2026-12-20: V663, L1 a, L2 a: P0d added (a foreman's fixed workers, `[local]`).
- 2026-12-20: P0a and P0b built and checked; then, by the developer's order ("write code first … then test and fix later"; then "write the code, and pause before beginning tests"), P0c–P9d and P7e built and committed with their tests, none run. Overhaul at `bf1bd954`; main at the notes' commit.
- 2026-12-20: the test phase, on the developer's "continue". Every step checked, fixing as they failed (each phase's log; Implementation_Notes for what was decided off the plan). The wire test took the lab PC down twice before its cause was found (Notes); every run since is memory-capped. Real bugs found and fixed: `overseer.state` named no scheduler or job; the Watch header filled its tab; a gone foreman read `lost`; an ended Run could look live (a late foreman write), so `--wait` never returned; `--wait` no longer said `lost`. The round's end: old fast 5218 passed / 18 failed, old slow 160 / 13, `tests3` 946 passed, `tests3 -m slow` 7 passed; every failure the same on `main` (Implementation_Issues). PM2: both Runs `done`, `m2/README` written. Overhaul at `b40c0201`.
- **Where the next session starts:** ⏸ M2, yours: open the app on the two Runs as `~/Himinbjorg/forge/scratch/v3/m2/README` says (each tab, `m`, `p` then `r`, a foreman job killed on the emulated Slurm). Then the round's review by another session. Open for you: Implementation_Issues (the checkpoint's plot tests and editor schema, the renamed commands in stable pages and old slow tests, a task's logs not in the app) and the Notes' item for review (a gone foreman's health, in 02).

## The ledger

Every item of 07's P7a–c and P9, of 01–06 that rounds 61–62 homed to round 63, and of round 62's review, each homed.

| Source | Item | Home |
|---|---|---|
| Round 62 review | R1 a suspect task's live holder denied its commit (I-278) · R2 the live doc past its cap · R3 points outside `--points` held `open` | P0a · fixed at the close (`d35d41a8`) · P9a |
| Round 62 issues | I-279 machine.toml's `[runs]` unread · I-280 `-D` into an imported table · I-281 `peak_rss_mb` never filled · its I1, tests written after the fix | P0b · P0c · Issues (P9a shows nothing unfilled) · closed at its close (no work left) |
| Round 62 notes | N23 an idle foreman offers itself whole · N27 an empty point's pack | P7a (Q2) · P9a (the watcher shows no Parquet as none) |
| Round 62 Postponed | Slurm · the watcher and the app | P7 · P9 |
| Round 61 Postponed (I-274) | `pytest-textual-snapshot` · the sweeps test that calls `print_plan` | Q1 · P9c |
| 07 P7a | scripts, `singleton`, `--requeue`; the probe | P7a |
| 07 P7b | keys, ZAP, `advertise` | P7b |
| 07 P7c | a lost foreman, replacements, walltime, `requeues` cap | P7c |
| 07 P7d | the drills on the cluster | round 64 (L3) |
| 07 P9a–c, M2 | view, Watch, tabs, plain watch; ⏸ M2 | P9a–c; PM2 |
| 01 | step 7 on Slurm; binds and advertises; stage foremen; foremen submitted; walltime; reassignment by `sacct`; `sbatch` failures; Authorisation | P7a; P7b; P7a; P7a; P7c; P7c; P7a; P7b |
| 02 | asks from the CLI and app, `kill`'s `scancel`; the last view in `logs/<attempt>/state/` read | P9d, P9b; P9a |
| 03 | readers for the log panel (`.avro`, `.parquet`, `.log.zst`) | P9a |
| 06 | all | P9a–d |
| The developer, 2026-12-20 | V663 a foreman's fixed workers · L1 `[local]` · L2 `parallelism` as its alias | P0d · P0d · P0d, its refusal round 65 (Postponed) |
