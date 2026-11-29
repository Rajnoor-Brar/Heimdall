# Round 13: implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-29, P1.2:** `jobqueue.ask` takes a run's id, not its entry (the plan's sketch said `entry`): `queue_run`, `queue_sweep`, `begun` and `prioritise` hold ids only. `framework/runner/jobqueue.py`.
- **2026-11-29, P1.2:** a cancel this command writes for its own never-begun run (`session_queue._cancel_own`) says a pending ask instead of raising, so the worker is still terminated as before. `framework/runner/session_queue.py`.
- **2026-11-29, P1.1:** P1.1's test and P1.2's fix are two commits; the test commit alone fails (slow-marked).
