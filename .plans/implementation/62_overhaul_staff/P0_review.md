# Round 62 · P0 · Round 61's review defects

Each was proven by round 61's review (its record in `.plans/Notes.md`), and each fix comes with that proof as a test, which fails first. Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

### P0a · A merge is ready at its point's quorum (S)

The defect: `workdb.transition`'s `blocked → ready` counts every need not `done` (`workdb.py:193-197`), and a merge needs every shard (`graph.py:121`). A spared shard is never `done`, so a point whose quorum is below its shards never merges. The review's probe (3 shards, quorum 2, two done, one spared) got `no transition blocked → ready (1 of its needs not done)`. Design 02 holds both rules: § Invariants ("a `ready` task has no `needs` that is not `done`") and Recovery 4 with 01's Commit ("reaching the quorum … makes its merge task `ready`").

- **Acceptance:**
  - `blocked → ready` for a `combine` task asks its point's `shards_done ≥ quorum`, not every need done. Every other task keeps "every need done". A running spare (not yet `cancelled`) does not hold the merge back.
  - Design 02 § Invariants' line reads: "A `ready` task has no `needs` that is not `done`, but a merge, which is ready at its point's quorum." The hypothesis machine (`test_workdb_machine.py`) holds the new invariant: a merge `ready` implies `shards_done ≥ quorum`.
  - The review's probe is a test in `tests3/core/execution/test_workdb.py`: it fails on `8ad17371`, passes after.
- **Check:** `$T3 tests3/core/execution/test_workdb.py tests3/core/execution/test_workdb_machine.py`.
- **Files:** `framework3/core/execution/workdb.py`, its two tests; `.plans/design_plans/31_overhaul/02_Records.md` (on `main`).
- **Seam:** the database.
- **Blocked by:** Q4.
- **Log:**
  - 2026-12-19, 47970391: `workdb.quorum_count` (shards done, plus shards with no task row, complete before their launch); a merge's `blocked → ready` asks it to reach the quorum and every need but its own point's shards done. The review's probe a test (fails on 8ad17371), a running spare holds nothing back, the hypothesis machine readies a merge only at its quorum. Design 02's invariant line and edge list corrected as Q4 a says. `$T3 tests3/core/execution` green.

### P0b · The live check before any write (S)

The defect: `initiate` writes the Run's `configs/` at step 2 (`initiator.py:71`) and checks for a live launch only at step 4 (`write_workdb` → `check_live`, `initiator.py:132`). So a launch refused as live has already swapped the live launch's inputs, which R3 says are immutable while a launch runs. Design 01's steps are in that order too (step 4 holds the check).

- **Acceptance:**
  - `check_live` runs after step 1 (configure), before anything is written, and again in step 4, against a launch started between the two.
  - Design 01's step 2 says "after the live check (step 4's three signs)".
  - The review's probe is a test in `test_initiator.py`: a launch refused under a held `overseer.lock` leaves `configs/` whole (its inode and a planted file kept). It fails on `8ad17371`, passes after.
- **Check:** `$T3 tests3/core/execution/test_initiator.py`.
- **Files:** `framework3/core/execution/initiator.py`, `test_initiator.py`; `01_Staff.md` (on `main`).
- **Seam:** a real launch on the fixture work.
- **Blocked by:** P0a.
- **Log:**
  - 2026-12-19, 668a5763: `check_live` runs after configure, before `configs/` is written, and returns what it saw (`Seen`: an endpoint, the state's seq); `write_workdb` checks again against it. The review's probe a test (fails on 8ad17371); a launch begun between the two checks refuses. Design 01's step 2 says it follows the check. `$T3 tests3/core/execution/test_initiator.py` green.

### P0c · The overseer's cpus, a key (S)

The defect: `initiate` reads `[slurm.overseer] cpus` with a default of 1 written in code (`initiator.py:75`), where 01 and 04 say 2. "By default" means a key in the default TOML. The graph places a run-level task on the overseer when `cores <= max(cpus − 1, 1)` (`graph.py:95`). So at `cpus = 1` a one-core task is placed on an overseer with no slot (01: `f00` has `cpus − 1`).

- **Acceptance:**
  - `[slurm.overseer] cpus`, default 2, is in `framework3/schemas/run.toml` and `schemas/defaults/`, read through the settings. No constant stands for it.
  - The place rule is `cores <= cpus − 1`. At `cpus = 1` every run-level task is placed `stage`.
  - Tests: the default read from the TOML; `cpus = 1` places a one-core `post` as `stage`; `cpus = 4` places it `overseer`.
  - `run.schema.json` is regenerated in the same commit. Round 61's P2a test (the copy's schema equal to the old code's) then compares the two after removing the keys the overhaul adds. Those keys are listed once, in `tests3/core/errand/added_keys.toml`, which this step starts and P5b, P6b and P8a extend. A key added without its line fails the test.
- **Check:** `$T3 tests3/core/tools/test_graph.py tests3/core/execution/test_initiator.py`.
- **Files:** `framework3/core/tools/graph.py`, `core/execution/initiator.py`, `schemas/run.toml`, `schemas/defaults/`, the two tests.
- **Seam:** the graph.
- **Blocked by:** P0b.
- **Log:**
  - 2026-12-19, ada3e243: `[slurm_overseer] cpus` (int ≥ 1, default 2) in run.toml, mounted at `[tree.slurm] overseer`; `initiator.overseer_cpus`; the place rule exactly `cores ≤ cpus − 1`. `added_keys.toml` and `test_added_keys` (the copy's run.toml less the added keys is today's; run.schema.json is `schema.json_schema()`, regenerated: it was stale in two `draw` descriptions). Phase end: `$T3 tests3` 715 passed; lint-imports 3 kept; old-tree diff empty.

**Phase end:** `$T3 tests3` whole; `lint-imports`; `git diff --stat 8ad17371 -- framework tests recipes` empty.
