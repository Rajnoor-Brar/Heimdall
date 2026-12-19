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
- **Log:**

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
- **Log:**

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
- **Log:**
