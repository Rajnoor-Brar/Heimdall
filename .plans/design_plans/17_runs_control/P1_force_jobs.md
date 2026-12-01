# P1 Force the job count down

`heimdall runs --jobs JOB M --force`: lower a running job's points at once to M *now*. The running points with the least progress are stopped and put back at the front of the run's todo, then rerun from scratch (gate 1).

## Context (read 2026-12-01)

- The cap today: `Stopper.set_parallelism` (`execute.py:99`). It is read at every dispatch in `run_points` (`execute.py:181`). Lowering starts no point until fewer than M run, and stops none.
- The request path: `cli_runs.set_jobs` writes `runs/<id>.control.json` (`runs.write_control`, `runs.py:339`) and sends SIGUSR2. `session_signals.apply_control` (`session_signals.py:60`) applies it on a daemon thread, never inside the handler.
- Stopping is run-wide today. `Stopper.requested` and `hard` are read by every point's supervisor loop (`execute.py:368-376`), which SIGINTs its tools, then SIGKILLs on `hard`. **No per-point stop exists.** This is the core of the phase.
- Progress per point lives in the bus's events (`progress`: `done`, `total`, `rate`), folded by the watch's reducer (`watch_reducer.State`), not by the worker. The worker's own `Recorder` counts points, not events.
- A stopped point is recorded `stopped`, with its partial outputs kept under `.partial` names (`watch_reducer`'s block text). It is rerun by a later `--rerun` or resume, never within the same run.

## Design

1. **Per-point stop.** Give `run_point` an `Event` of its own, kept by `run_points` in a `{future: (plan, event)}` map. The supervisor loop treats a set event as `stopper.requested` for that point alone: SIGINT, then the ladder's graces. The cause is `"requeued"`, not `"stopped"`.
2. **Progress in the worker.** A small bus subscriber in the worker keeps each running point's `done/total` (gate 2 Q1), from the same `progress` events the views read. No new event kind is needed.
3. **The request.** The control file gains `force: true`. `apply_control` sets the cap, then asks `run_points` (through the `Stopper`: `stopper.shed = n`) to stop the `running - M` points with the least progress.
4. **Back to todo.** When a future's result has cause `requeued`, `run_points` puts its plan back at the front of `todo`. It counts as neither done nor failed. Its partial outputs are removed before its rerun, since it reruns from scratch. The point's attempt is still recorded (an attempt with cause `requeued`), so `heimdall log` shows it.
5. **Said.** A `parallelism` event with `forced: [points]`. The views say `3 points at once now (was 6): requeued p4, p7, p9`. The CLI prints the same.

## Not yet specified

- A point whose tools ignore SIGINT past the ladder: does `--force` escalate to SIGKILL, as `hard` does? Recommended: yes, after the ladder's graces, since its outputs are discarded anyway.
- A combine stage's groups or a post point: refused or left alone? Recommended: `--force` sheds only `run_points`' points; elsewhere it is the plain cap.

## Checks

- A fake supervisor test: of 4 running points with progress 10/20/80/90 %, `--jobs 2 --force` stops the 10 % and 20 % ones, and they rerun after the others. The test's tools are real processes, not a fake of the signal, so the stop ladder is proven.
- The slow suite's detached-run tests, unchanged.
