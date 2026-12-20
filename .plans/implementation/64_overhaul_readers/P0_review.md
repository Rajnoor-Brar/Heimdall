# Round 64 · P0 · Round 63's review defects and open issues

Each is from round 63's review (its record in `.plans/Notes.md`) or its Implementation_Issues (now `.plans/Issues.md`). Each fix comes with its proof as a test that fails first. Names (`T3` …) are [00_Plan § How a step is done](00_Plan.md#how-a-step-is-done)'s.

### P0a · A tool dies with its worker (S)

The defect (round 63's review, R1; I-283): each tool runs in its own process group (`supervisor.py:215`, `process_group=0`) and nothing ends it when its worker dies by SIGKILL. A worker is its tools' subreaper (`supervisor.py:44`), so once it is gone they are reparented to the user's `systemd --user`. A Rivet copy of a deal group then blocks for ever opening its FIFO, whose writer is gone. The review found 50 such Rivets (about 93 MB each, 4.6 GB in all) left by five runs of `tests3/integration/test_slurm_emulated.py::test_a_foreman_job_killed_mid_run_is_replaced_and_the_run_ends_done`, and a sixth run left 10 more. The emulated `scancel` and a `kill -9` of the job's group miss them, as an OOM kill of a worker or a `kill -9` of a direct run's overseer would. A real Slurm's cgroup would not leave them.

- **Acceptance (Q2 a):**
  - Each tool is started with `PR_SET_PDEATHSIG = SIGKILL` set in the child before its `exec` (a `preexec_fn` calling `prctl` through ctypes, from the thread that runs the worker's loop, which lives as long as the worker). A tool whose worker dies is killed by the kernel.
  - The emulated Slurm (`tests3/fake_slurm.py`) ends a cancelled or killed job as a cgroup would: every process of the job's session, its tools' groups included.
  - Tests: a process worker SIGKILLed mid-task (Demo/jets, a deal group) leaves no process of its task within 5 s (`/proc` scanned for the task's token, `HEIMDALL_TASK_TOKEN`); `test_slurm_emulated.py` leaves none after it ends.
- **Check:** `$T3 tests3/core/execution/test_supervisor.py`; `$T3 -m slow tests3/integration/test_slurm_emulated.py`, then `pgrep -f "rivet -o .*forge/scratch/v3/pytest"` finds nothing.
- **Files:** `framework3/core/execution/supervisor.py`, `tests3/fake_slurm.py`, the tests.
- **Seam:** a real worker process and its tools.
- **Blocked by:** Q2.
- **Log:** 2026-12-20 done, `133957c5`. `test_a_tool_dies_with_its_worker` (the harness SIGKILLed mid-tool) failed on the old supervisor, passes; `test_supervisor.py` 12 passed; `-m slow test_slurm_emulated.py` 3 passed in 73 s, its teardown now asserting no process left in the test's scratch (`fake_slurm.held_in`); `pgrep -x rivet` none after. The emulated Slurm ends a job's session (`/proc/*/stat`'s sid), not only its group.

### P0b · A Slurm run whose foremen are all given up ends (S)

The defect (round 63's review, R2; I-284): once each size has been lost past `[slurm] replace` (or failed its `sbatch` retries), `Submitter.given_up` holds every size and nothing more is submitted. On a Slurm launch `f00` takes only the overseer's own tasks (`Overseer._slurm`, `places = ("overseer",)`), so the foremen's tasks stay `ready` for ever, `finished()` stays false, and the overseer never ends. The review's probe (planted as round 63's `test_past_replace_losses_of_a_size_is_a_failure_and_no_replacement`, then 50 turns over 50 minutes) is in the review's record.

- **Acceptance (Q3 a):**
  - When no foreman is alive or submitted and every size is given up while foremen's work remains, the overseer fails each such task (cause `slurm`, its tries left as they are), logs a Failure `slurm.no_foremen` naming the sizes, and the run ends `failed`. A relaunch takes those tasks again (V629's reset).
  - The probe is a test in `tests3/core/execution/test_slurm_faults.py`: it fails on `b40c0201`, passes after.
  - Design 01 § Failure modes gains the line.
- **Check:** `$T3 tests3/core/execution/test_slurm_faults.py tests3/core/execution/test_overseer.py`.
- **Files:** `framework3/core/execution/overseer.py`, `slurm.py`, `framework3/schemas/logs.toml`, the test; `01_Staff.md` (on `main`).
- **Seam:** the overseer with fake foremen (`test_slurm_faults.py`).
- **Blocked by:** Q3.
- **Log:** 2026-12-20 done, `be1c22ce`. The probe `test_every_size_given_up_with_work_left_fails_that_work_and_the_run_ends` timed out ("the answer never came") on the old code, passes; slurm_faults, overseer, submitter, logging 149 passed. The task machine gains `blocked|ready → failed` cause `slurm` (`workdb.SLURM`); `Submitter._no_foremen` fails them and their dependants (`Overseer._failed`), each with a `task.failed`. Design 01 § Failure modes gained its row (on `main`).

### P0c · A task's logs in the app (S)

Round 63's Implementation_Issues (I-285): `core.watcher.logs.task_logs` reads a task's tool logs (tested), but neither the app nor `runs` shows them, so M2's "a task's logs" could not be tried.

- **Acceptance:**
  - In the Watch tab, `l` on a worker or point row opens a log screen of that task's tools (`task_logs`): each tool's records at the chosen criticality and above, its `.log` tail when there is one, worded by the catalogue. `escape` goes back.
  - `env/heimdall3 runs -l <AER> <task>` prints the same, plain.
  - A snapshot test of the log screen from P9a's fixtures; a subprocess test of `runs -l`.
- **Check:** `$T3 tests3/core/ui tests3/core/cli/test_runs.py`.
- **Files:** `framework3/core/ui/screens/logs.py`, `screens/watch.py`, `framework3/core/cli/runs.py`, the tests and snapshot.
- **Seam:** the app under `run_test()`.
- **Blocked by:** none.
- **Log:** 2026-12-20 done, `9d075ba0`. `tests3/core/ui tests3/core/cli/test_runs_watch.py tests3/core/watcher` 41 passed; the snapshot `watch-task-logs-120x40.svg` read (title, four lines: two tool lines, the warning, the `.log` line). Off the plan: `l` keeps its fold elsewhere, the screen starts at every criticality, the CLI tests sit beside the fixture (Implementation_Notes).

### P0d · `main`'s own failing tests (M, on `main`)

I-270, I-271, I-273 (round 61's), and round 63's Implementation_Issues (I-286, I-287): both old suites fail the same on `main` and `overhaul` (fast 18, slow 13 at round 63's end), so P10's moves have no green baseline to be compared with.

- **Acceptance:**
  - **Generated (I-270, I-271):** `framework/schema/run.schema.json` and the four generated pages (`docs/reference/settings/errand.md`, `settings/plot.md`, `commands.md`, `MAP.md`) regenerated from their sources on `main` (`heimdall utils build --framework docs`); `test_the_editor_schema_is_current` and `test_the_generated_pages_are_current` green.
  - **The checkpoint (I-286, Q4 a):** the developer's checkpoint `92783284` (`draw` unset draws `totality` only, `docs/live/draw-default-totality.md`) is the behaviour. The 15 tests of `tests/integration/test_plot_stage.py`, `test_plot_numbers.py::test_a_set_tables_stats_key_is_checked_at_plan_time` and the slow `test_gates_combine.py::test_a_set_draws_one_shard_as_its_own_curve` that expect every set drawn name the sets they draw with `draw`, as the live doc says a user now does. No code changes, and no fixture changes but with its test.
  - **Old names (I-273, I-287, Q5 a):** the three stable pages that name renamed commands (`docs/stable/internals/runs-listing.md`, `docs/stable/design/decisions/watching.md`: `heimdall watch`, `heimdall stop`; `docs/stable/start/everyday.md`: `heimdall stats`) say today's names, on the developer's order (Q5); the ten slow tests that call old names call today's.
  - **The two left of I-273:** `test_cluster_emulated.py::test_a_point_run_as_a_job_equals_the_same_point_run_here` and `test_report_draw.py::test_a_folder_never_drawn_is_drawn_for_its_report` (an `IndexError`) each fixed with its cause named, or `blocked` with its output in Implementation_Issues.
  - Then `main` is merged into `overhaul`, each copied source ported (`test_copies`).
- **Check:** on `main`: `$LIGHT python -m pytest -q -m 'not slow'`, then `-m slow`, each alone: no failure, or only a `blocked` one named; on `overhaul`: `$T3 tests3/test_copies.py`.
- **Files:** the named tests, `framework/schema/run.schema.json` and the four pages (generated), the three stable pages; on `overhaul`, the merge.
- **Seam:** the old suites.
- **Blocked by:** Q4, Q5.
- **Log:** 2026-12-20 done on `main`: `ea2eac0d` (schema and pages regenerated), `2bfcd785` (the checkpoint's plot tests name their sets), `192fda5d` (three stable pages, Q5), `77eda99a` and `9b6789a5` (the slow tests call today's commands), `6e67f699` (the marks test's across document). `main`'s fast suite 5215 passed and 1 failed, that one fixed (`6e67f699`) and rerun: 1 passed; the slow suite 173 passed. Both green: P10's baseline.
