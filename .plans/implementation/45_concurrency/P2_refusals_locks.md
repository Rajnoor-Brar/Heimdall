# P2 · K7 and K2

**P2.1 K7: `run --here` beside a live submission** (S).
- `heimdall run` gains `--force` (`cli_parse.py`, beside `--here` at `:141`). On a login node with `--here`, it runs beside live jobs. Anywhere else it is refused: "--force goes with --here on a login node".
- A `--here` run on a login node that executes points (not `--plan`, `--why` or `--show-config`; `run` among its stages) makes `cluster.refusals`' live-jobs check before configuration writes anything. The check is the same function, factored out of `refusals` (`cluster.py:275-293`) as `live_submission(planned, force)`. The refusal says "the submission <stamp> still has jobs pending or running; --here would run the same points beside them, with locks that do not meet across nodes (V516)". Its hint is `heimdall cluster … --status`, or `--force`.
- No `squeue` on the node: refused, as `cluster` refuses, unless `--force`.
- Acceptance: with a stub `squeue` saying `RUNNING`, a `--here` run is refused; with `--force` it runs; with no submission it runs; on a workstation `--force` is refused.
- Check: `python -m pytest -q tests/runner/test_site.py tests/runner/test_cluster.py`.
- Files: `framework/runner/cli.py`, `cli_parse.py`, `cluster.py`, the session's configuration step that calls it (read where `cluster.refusals` is called and call the new check beside it); the tests.
- Seam: `heimdall run` through `cli.main` with `HEIMDALL_ROLE=login` and stubs first on PATH.
- Blocked by: —.
- Log:

**P2.2 K2: the prepare lock heard a stop** (S).
- `_prepare_lock(directory, stopper)` (`execute.py:223`) polls: `LOCK_NB` with the sleep `PointLock.acquire` uses (`record.py:399-415`).
- A halted stopper ends the wait: the point ends stopped, as a point stopped while queued does.
- The thread lock is taken the same way, by `acquire(timeout=…)` in the loop.
- The point's caller passes its `PointStop`.
- Acceptance: a child process holds the entry's `flock`; the run is stopped; the point ends within two polls, stopped. Without a stop, it proceeds once the child releases.
- Check: `python -m pytest -q tests/runner/test_sherpa_prepare.py tests/runner/test_force_jobs.py`.
- Files: `framework/runner/execute.py`; the test.
- Seam: `run_point` on a fixture with a prepare step, the lock held by a `multiprocessing` child.
- Blocked by: —.
- Log:
