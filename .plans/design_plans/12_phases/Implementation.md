# 12 · Implementation method

One round, after 11's steps 1.1–2.3. One concern a commit, the test failing first. Tests write only `forge/scratch/`.

### Step 1.1 · `find_work` memoised (XS) · closed 1.1
- **Check:** `pytest tests/runner -q -k "work or paths"`; the 480-point timing before and after, in the round's log.

### Step 1.2 · The covering set; the rest checked at a point's start (S) · closed 1.2
- **Acceptance:** a fixture sweep with a bad line in one value of one quantity is refused in configuration; a bad line that only one combination makes fails that point at its start, named; the 480-point configuration plans under 3 s.
- **Files:** `tools.py` (`check_cards`, `covering_points`), `cli.py` (`build_plans` at `:490`), `execute.py` (a point's start).
- **Check:** `pytest tests/runner/test_tools.py tests/integration/test_checks.py -q` (or the files the grep of `check_cards` finds). **⏸** the timing.

### Step 2.1 · `configure` and `commit`; every path through them (M)
- **Acceptance:** a config error on a terminal run, with `--detach`, with `--queued-to` and in a sweep is refused before any worker is spawned; `--plan` writes nothing; a sweep asks every question before the first runs.
- **Files:** `cli.py` (`cmd_run`, `background`, `queue_run`, `queue_sweep`), new `framework/runner/configure.py` if `cli.py` would grow past its size.
- **Test seam:** `tests/integration/test_detached_runs.py`, `tests/runner/test_live.py`.
- **Check:** `pytest tests/runner/test_live.py -q`, then `tests/integration/test_detached_runs.py` alone.
- **Blocked by:** P3, 11's step 2.2.

### Step 3.1 · Execution from the Run's records (M)
- **Acceptance:** a queued run, its config edited after it was queued, runs what was queued; a point whose identity changed is failed, named, before its tool runs.
- **Files:** `cli.py` (the worker's start), `record.py`.
- **Check:** `pytest tests/integration/test_detached_runs.py -q -k queued` alone.
- **Blocked by:** 2.1, P1.

### Step 4.1 · `--resume-queue`, plot jobs, cluster (S each)
- **Blocked by:** 3.1, P5, P6; 03's P5 for plot jobs.
