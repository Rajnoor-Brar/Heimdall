# Round 63 · P0 · Round 62's review defects and open issues

Each is from round 62's review (its record in `.plans/Notes.md`) or its Implementation_Issues (now `.plans/Issues.md`), and each fix comes with its proof as a test, which fails first. Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

### P0a · A suspect task's live holder may commit (S)

The defect (round 62's review, R1; I-278): `Overseer._on_Commit` denies any state but `leased`, `running`, `committing` and `done` (`overseer.py:408-412`). A task whose lease ran out is `suspect` (`_expire`, `overseer.py:498-502`), and its holder's `Commit` with the live fence is then denied (`CommitDenied`, "fence 1 is not the live one (1, suspect)"). The worker writes nothing more and drops the task; no beat names it again, so nothing moves it out of `suspect`. On a direct run nothing else ever does (no `sacct`, and `f00` re-says `Hello` only to a new overseer), so the run never ends. The review's probe planted exactly this: a lease expired, then the holder's `Commit` before any beat. Design 01 § Leases says a suspect task is "not yet free", and 07 P7d's drill ("SIGSTOP a foreman past its lease: no double commit") expects its commit to land. `Failed`, `Cancelled` and `Requeue` (`:433-466`) have the same gap.

- **Acceptance:**
  - A `Commit`, `Failed`, `Cancelled` or `Requeue` whose fence is a `suspect` task's live fence first moves it `suspect → running` (cause `kept`, as a beat does), then is handled as for a running task. A stale fence is still denied.
  - The review's probe is a test in `tests3/core/execution/test_overseer.py`: it fails on `11be8398`, passes after. A second case: `Failed` from a suspect task costs its try and readies it.
  - Design 01 § Leases says it: "A message with the live fence from a suspect task's holder is proof the holder lives: the task is running again."
- **Check:** `$T3 tests3/core/execution/test_overseer.py tests3/core/execution/test_workdb_machine.py`.
- **Files:** `framework3/core/execution/overseer.py`, the test; `01_Staff.md` (on `main`).
- **Seam:** the overseer with fake clients, as `test_overseer.py`.
- **Blocked by:** Q3.
- **Log:** 2026-12-20 · `13d07318` (overhaul) · checked: `test_overseer.py` 17 passed. Design 01 § Leases says it (`d25786ed`, main).

### P0b · machine.toml's `[runs]` read (S)

Round 62's I4, I-279 (A14 unbuilt): `worker.runs_defaults()` reads `schemas/defaults/runs.toml` alone, and today's retired keys' Notice is never written.

- **Acceptance:**
  - `[runs]` is `schemas/defaults/runs.toml` under machine.toml's `[runs]` (`HIMINBJORG`'s, the shadow machine's in tests), under `--runs` (a test's). One function reads it, and the overseer, foreman, worker and initiator all use it.
  - Today's own keys (`live_every`, `heartbeat`, `stalled_after`; `launch.py:306`) are ignored, each with a Notice `settings.retired` in the overseer's stream. An unknown key is refused naming the nearest, as today's `[runs]` refuses (F4 of round 62).
  - Tests: a shadow machine.toml's `[runs] lease = 30` reaches the overseer; a retired key gives its Notice and changes nothing; a typo is refused.
- **Check:** `$T3 tests3/core/execution/test_runs_settings.py`.
- **Files:** `framework3/core/execution/settings.py` (new: `runs()`), `worker.py`, `overseer.py`, `foreman.py`, `initiator.py`, `framework3/schemas/logs.toml` (`settings.retired`), the test.
- **Seam:** a shadow machine.toml.
- **Blocked by:** none.
- **Log:** 2026-12-20 · `0b7fe2bf` (overhaul) · checked: `test_runs_settings.py` and its neighbours passed (the retired Notice needs intensity 4: crit 1).

### P0c · `-D` after the imports (S, on `main` first)

Round 62's I5, I-280, under Q4 a. `config_chain.apply_sets` (`framework/runner/config_chain.py:385`) writes `-D` into the errand file's table before `_with_imports` merges the imported files. A table that lives only in an import is then shadowed by a new one holding the `-D`'s key alone. The stable guide already says `-D` comes last, over everything a file gives (`docs/stable/guide/errand-file.md:81-83`), so the code is wrong and the doc right: no doc changes.

- **Acceptance:**
  - On `main`: `-D` keys are applied to the merged errand, after the imports. A `-D` of a key in an imported table changes that key alone. A test on the fixture work (an errand importing its configuration's table; `-D cfgs.<key>.events=N`) fails first: today it plans one point named `point`. After the fix it plans the imported table's points at N events.
  - Every identity and seed of `tests3/fixtures/plans.json` and `tests/golden/` is unchanged (no recorded plan uses such a `-D`).
  - `main` is merged into `overhaul`, and `test_copies` names `config_chain.py`; the fix is ported to the copy in the merge's commit.
- **Check:** on `main`: `$LIGHT python -m pytest -q tests/runner/test_config.py tests/golden`; on `overhaul`: `$T3 tests3/core/errand tests3/golden tests3/test_copies.py`.
- **Files:** `framework/runner/config_chain.py` and `tests/runner/test_config.py` (on `main`); `framework3/core/errand/config_chain.py` (the port).
- **Seam:** planning.
- **Blocked by:** Q4.
- **Log:** 2026-12-20 · `d4f3bcae` (main), merged into overhaul `f0253201`, live doc `0a630abc` · checked 2026-12-20: `test_errand_file.py`, `test_config.py`, `test_groups.py` 119 passed, but `test_groups`' stable-page names (Issues); its issue number left the code (`24094287` overhaul, `e3020420` main), the copies ported (`22a50756`).

### P0d · A foreman's workers, and `[local]` (M)

The developer's word of 2026-12-20: V663 (in `docs/live/overhaul-decisions.md` on `overhaul`), L1 a and L2 a. Round 62's foreman counts free cores (`foreman.py:462-480`: `free()`, `Want(cores=…)`, `WHOLE`) and spawns `cores ÷ the smallest task's cores` workers (`foreman.py:254`). With Pythia (1 thread) and Rivet (`core_weight` 0.5) each point task counts ⌈1⌉ + ⌈0.5⌉ = 2 cores, so an 8-CPU foreman runs 4 points, where today's `cluster.slots` (`cluster.py:268`) runs 5: P + ⌈P/2⌉ ≤ 8. A numeric `parallelism` is read and never used by the new staff.

- **Acceptance:**
  - `framework3/core/execution/sizing.py` holds today's `cluster.slots` and `execute.auto_parallelism`, copied (`COPIED.toml`), over the copied `tools_point.demand`.
  - A foreman has a fixed number of workers, each running one task at a time. A `Want` says a worker is free and carries no cores; `order.pick` takes no cores; `WHOLE`, `free()` and `min_cores` go. V648 and V655 are replaced.
  - **Direct:** `f00` has `[local] workers` workers: a number, or `"auto"` (default), the largest P whose demand by the costliest task fits `[local] cores`. The initiator writes it as `meta.workers`.
  - **Slurm:** a foreman job of S CPUs has `slots(plans, S)` workers, written into its script as `--workers N` (P7a); a stage foreman's, over its stage's tasks at its CPUs. `[local]` is not read.
  - `[local]`, layered as `[slurm]` is (`cluster.settings`, `cluster.py:77`): machine.toml's, under the work dir's `heimdall.toml`, under the errand file's, a configuration's, `-D`. Its keys, each in `run.toml` and `added_keys.toml`:
    - `workers`: an int ≥ 1 or `"auto"` (default `"auto"`);
    - `cores`: an int (the first N of the usable cores) or a CPU list (`"0-5"`, `"0,2,4-7"`), set as the overseer's affinity at its start (`os.sched_setaffinity`), so every process it starts inherits it; it narrows a `taskset`, never widens it; default all usable;
    - `nice`: an int 0–19 (default 0), `os.nice` at the overseer's start.
  - **`parallelism` (L2 a):** until round 65's switch an errand's or configuration's `parallelism` is read as `[local] workers`, with a Notice `settings.renamed` naming `[local] workers`. Both set: refused, naming both. At the switch it is refused (Postponed, round 65).
  - `id_widths` (V631): the worker digits from `meta.workers` (direct) or the largest `slots` of `[slurm] sizes` (Slurm).
  - `--plan` says the workers and how: `f00: 5 workers ([local] workers = "auto": 5 + ⌈5 × 0.5⌉ = 8 ≤ 8 cores)`.
  - Tests: Pythia + Rivet fixtures: 8 cores give 5 workers on both paths; `[local] workers = 3` gives `f00` 3; `parallelism = 3` gives 3 and the Notice; both set refused; `[local] cores = "0-1"` seen as the affinity of a worker's tool process; `nice = 10` seen in `/proc/<pid>/stat`; a Slurm plan with `parallelism = 4` gives `slots` and today's note.
- **Check:** `$T3 tests3/core/execution/test_sizing.py tests3/core/execution/test_foreman.py tests3/core/execution/test_overseer.py tests3/core/execution/test_local.py`.
- **Files:** `framework3/core/execution/sizing.py`, `foreman.py`, `overseer.py`, `order.py`, `wire.py`, `initiator.py`, `framework3/core/errand/config.py` (the alias), `framework3/schemas/run.toml`, `run.schema.json`, `logs.toml` (`settings.renamed`), `added_keys.toml`, `COPIED.toml`, `docs/live/overhaul.md`, the tests.
- **Seam:** the overseer with fake clients (`test_overseer.py`), a real `f00` for the affinity and nice cases.
- **Blocked by:** P0b (the settings module).
- **Log:** 2026-12-20 · `b3432c2d` (overhaul) · checked 2026-12-20: 36 passed; then workers sized by the shards (`a9c74b15`), `work_meta`'s `[local]` in its test (`22a50756`). Off the plan: `--slots`, not `--workers`; the `--plan` line in P9c; Notices through `meta.notices` (Implementation_Notes).
