# P4 · Phases as processes, locally

Blocked by: P2. Size: L, split at the round. Verified when: a local run's pre, points and finish run as three processes; a finish started before its points job ended waits on the lock.

**4.1 `points.lock` (S).** A points job holds `launches/<stamp>/points.lock` shared from its start; a finish job takes it exclusive before its first stage, waiting, and says so. On Slurm too. Files: `launch.py`, `session.py`. Check: a test of a finish started while a points process runs. Seam: two real processes.

**4.2 The thin run manager (M).** The local worker (`runs.spawn`, `runs.py:779`) starts each phase's jobs (`heimdall run <Run> --as-configured --stages …`, as Slurm's are) and waits on them: pre afterok, points, then finish afterany, then sync; it ends the registry entry as the finish job does on Slurm (`cluster.ended`, `cluster.py:671`). The queue (`session_queue.py`) and `--detach` keep their meaning. Files: `session.py`, `session_queue.py`, `runs.py`, `stages.py`. Check: `python -m pytest -q tests/runner/test_session*.py tests/runner/test_queue*.py tests/integration/test_gates_run_sweep.py`. Not yet specified: whether the manager is the typed command's own worker or a process under it, settled at the pickup by what `session_queue` needs.

**4.3 `--resume` starts the next phase (S).** A launch whose phase ended and whose manager is gone: `heimdall runs --resume JOB` starts the next phase from `launch.json`. Files: `cli_runs.py`, `launch.py`. Check: a test killing the manager between points and finish.
