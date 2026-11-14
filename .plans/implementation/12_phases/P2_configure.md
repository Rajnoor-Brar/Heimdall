# Phase 2 · `configure` and `commit`

### Step 2.1 · Every path through them; the entry from configuration (M)
- **Acceptance:** R4, R5, R7. A config error is refused before any worker is spawned on a terminal run, with `--detach`, with `--queued-to` and in a sweep (no process, no entry: `runs.entries()` unchanged); `--plan` writes nothing; a sweep configures every configuration before the first executes; `configured: …` printed as Functional §1; `heimdall runs` lists an accepted run before its worker starts; the worker takes over its entry.
- **Files:** new `framework/runner/configure.py`; `framework/runner/cli.py` (`cmd_run` `:925-941`, `background` `:1240`, `queue_run` `:1055`, `queue_sweep` `:1116`, the run parser, `_begun` `:1085`); `framework/runner/runs.py`; `docs/live/phases.md`; `tests/runner/test_live.py`, `tests/integration/test_detached_runs.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py tests/runner/test_imports.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py`
- **Blocked by:** 1.2.

## Log
