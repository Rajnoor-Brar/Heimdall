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
