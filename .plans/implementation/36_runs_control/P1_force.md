# P1 `--jobs JOB M --force`

Design: [design 17 P1](../../design_plans/17_runs_control/P1_force_jobs.md).

## Steps

**P1.1 The per-point stop and progress** (`execute.py`). `_PointStop(run)` proxies the run's `Stopper`. Its `shed` adds to `requested` and `halted`, and `progress()` is its tracked tools' largest `done/total`. `Stopper.track(state)` does nothing. `run_group` calls `stopper.track(state)`. `run_points` keeps `{future: (plan, stop)}`. While `stopper.force` is set, it sheds the `running - cap` points with the least progress, then clears it. A future that ended shed, while the run is not halted, goes back to the front of `todo` and counts as nothing. A shed point's result has cause `requeued`; `blame` gives `requeued`; `_finished` emits the point state `requeued`.
- Check: `python -m pytest -q tests/runner/test_force_jobs.py`. 4 points of real `sleep`-like tools; progress set through the tracked states; `force` with cap 2 sheds the two least advanced; both rerun after; done = 4.
- Blocked by: —. Log: —

**P1.2 The request** (`runs.write_control(..., force=)`, `session_signals.apply_control`, `cli_runs.set_jobs(..., force)`, `cli_parse` `--force`, `_jobs_typed` `M!`). Refused: `--force` without `--jobs`.
- Check: `tests/runner/test_runs.py -k jobs`.
- Blocked by: P1.1. Log: —

**P1.3 The views** (`watch_reducer`: `requeued` pops the point, counts nothing, says `<point>: requeued by --jobs --force: it runs again from its start`; the `parallelism` say adds `, forced` when the event says so).
- Check: `tests/runner/test_live.py -k requeued`.
- Blocked by: P1.1. Log: —
