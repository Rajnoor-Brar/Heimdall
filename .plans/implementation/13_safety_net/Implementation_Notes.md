# Round 13: implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-29, P1.2:** `jobqueue.ask` takes a run's id, not its entry (the plan's sketch said `entry`): `queue_run`, `queue_sweep`, `begun` and `prioritise` hold ids only. `framework/runner/jobqueue.py`.
- **2026-11-29, P1.2:** a cancel this command writes for its own never-begun run (`session_queue._cancel_own`) says a pending ask instead of raising, so the worker is still terminated as before. `framework/runner/session_queue.py`.
- **2026-11-29, P1.1:** P1.1's test and P1.2's fix are two commits; the test commit alone fails (slow-marked).
- **2026-11-29, P2.2:** the floor is checked in `configure.commit` itself (every run path reaches it first, before `remove_points` and the snapshot) and in `cmd_plot` / `cmd_stats` after the worker branch, so a plain drawing (no job) is refused too, not only `plot_configured`'s. `framework/runner/configure.py`, `cli_plot.py`.
- **2026-11-29, P2.2:** `recipes/build_stack.py`'s `MACHINE_TABLES` gains `disk`: the stack build refuses any table it does not know, so a machine.toml with `[disk]` would have stopped a build.
- **2026-11-29, P2.3:** the plan's premise (a stamp left over a torn pair keeps it) holds only where `plot._clear` leaves a set's folder; the explicit unlink makes the order hold there too. The test makes the set's folder a link to reach that case.
- **2026-11-29, P3.1:** the registry's folder moved to `paths.runs_folder()` (`RUNS_VAR`), `runs.folder()` returning it, so `events` names it without importing `runs` (`test_imports` refuses the cycle). `framework/runner/paths.py`, `runs.py`, `events.py`.
- **2026-11-29, P3.1:** `live_runs` compares registries resolved, so `~`, a relative `HEIMDALL_RUNS` or a link name the same registry. `framework/runner/house_status.py`.
