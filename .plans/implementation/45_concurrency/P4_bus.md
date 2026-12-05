# P4 · K4: no file written on the emitting thread

**P4.1** (S).
- A `Writer` in `events.py`: a subscriber that `put_nowait`s each event on its own queue, and a thread of its own that hands them to the wrapped object in order. `close()` drains, then joins.
- `Journal` and `Recorder` are subscribed through it.
- The session closes each writer before reading the Recorder's state at the run's finish, or before the finish writes the entry. Read `session.py` for where the Recorder is closed and the entry finished.
- The Recorder's own lock stays, because the finish and the writer thread both reach it.
- An error in a wrapped subscriber is said once on stderr and the writer goes on, as a hub client's is handled.
- Acceptance: the audit's closer. With a subscriber that sleeps 2 s per event, a tool's reader keeps draining: a fake tool writing 1 MB to stdout ends in well under the sleep total, and `last_activity` advances. The Journal's file and the registry entry hold every event and the final state after the run ends, in order.
- Check: `python -m pytest -q tests/runner/test_live.py tests/runner/test_runs.py tests/runner/test_runlog.py tests/runner/test_logging.py`; then `tests/integration/test_detached_runs.py`.
- Files: `framework/runner/events.py`, `runs_recorder.py` (if its timing changes), `session.py`; the tests.
- Seam: a `Bus` with a real `Journal` and `Recorder`, a fake tool through `status`'s reader.
- Blocked by: —.
- Log:
