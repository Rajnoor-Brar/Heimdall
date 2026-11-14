# Phase 4 · `--resume-queue`, cluster; the round's end

### Step 4.1 · `--resume-queue` (S)
- **Acceptance:** R8. A lost queued run that never executed relaunches from its `config/`; its config edited meanwhile does not reach it; the help says so.
- **Files:** `framework/runner/cli.py` (`:291-293`, `resume_queue` `:2339`); `tests/integration/test_detached_runs.py` (or the test `grep -rln resume_queue tests` finds).
- **Check:** alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py -k resume`
- **Blocked by:** 3.1.

### Step 4.2 · Cluster submission through `configure` and `commit` (S)
- **Acceptance:** R9. `heimdall cluster --dry-run` configures and writes nothing; a submission begins one entry, writes `config/`, and its jobs execute from it; a config error refused before `sbatch`.
- **Files:** `framework/runner/cli.py` (`cmd_cluster` `:1774`), `framework/runner/cluster.py` (`submit` `:215`, `:293`); `tests/runner/test_cluster.py`, alone `tests/integration/test_cluster_emulated.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_cluster.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_cluster_emulated.py`
- **Blocked by:** 3.1.

### Step 4.3 · The live doc, the full suite, the report (XS)
- **Acceptance:** `docs/live/phases.md` complete (Now holds the two phases; Decisions R1–R9; Stable pages need: each page `affects` names). The fast suite, then the slow suite alone, against 0.1; Progress current; the report.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 4.1, 4.2.

## Log
- **4.1 done.** R8: `resume_queue` relaunches from its Run's `config/` every lost run whose latest Run has `snapshot.toml` (`cli._snapshotted`, where it was `bool(e.records)`: a Run named without a snapshot made `resume_snapshot` refuse); the line for the rest says `(no config/ recorded: from its own argv, against today's configs/)`; the help's parenthetical is now "each from its Run's config/: what was configured"; the docstring says so. Found by the new integration test, both pre-existing and in scope (a relaunch of a queue is how R8 runs): `cli._with_option(argv, "--detach", None)` dropped the token after `--detach` too, so a relaunch's `… --detach --queued-to X` lost its `--queued-to` and ran at once, `X` taken for a configuration (`SWITCHES` now: a switch is removed alone); and `queue_run` took a new id, not `$HEIMDALL_RUN_ID`, so the lost run's `resumed_by` named a run that never existed (it takes the id as `background` does). Tests: `tests/integration/test_detached_runs.py::test_resume_queue_relaunches_a_lost_queued_run_from_what_was_configured` (a head run and a run queued to it, both workers killed (SIGKILL) as a reboot would, the queued one's values edited; `--resume-queue`: the run relaunched as its `resumed_by` names, waits its turn, runs the configured values, 2 done) — not run on `e9a166c`: the id it waits for is not the one relaunched there, so it would only time out; `tests/runner/test_queue.py::test_a_switch_is_removed_alone_and_a_relaunch_keeps_its_queue` (on `e9a166c`: `assert ['run', 'P/z', 'x'] == ['run', 'P/z', '--queued-to', 'x']`) and `::test_resume_queue_relaunches_…` with its third run naming a Run without a snapshot (on `e9a166c`: `assert 2 == 0`, refused). Check: `test_detached_runs.py -k resume` alone 1 passed (8.6 s); `test_queue.py` 23 passed. Live doc: V334.
