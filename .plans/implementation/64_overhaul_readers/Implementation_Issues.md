# Round 64 · Implementation issues

Each finding left open: the command, its output, and what it blocks.

- **2026-12-20 · P10b · the Demo's reproduction verdict varies, on `main` too.** `heimdall u-rec reproduce <Demo/jets single's provenance> --plain` on `main` said `jets.root: differs`, `jets.yoda: differs` once and `the same values` for both on another Run of the same setup; the new tree's `u-rec reproduce` the same way. Likely the point dealing its events to ten Rivets (`copies = 10`): which Rivet gets which event is a race. `test_readers_b` compares which products are compared, and that each exit agrees with its own verdicts, not the verdicts. Blocks nothing; it questions V77's promise for a dealt point.
- **2026-12-20 · P10b · `tests3/core/execution/test_foreman.py::test_a_worker_killed_mid_task_is_respawned_and_its_task_requeued_at_no_try` timed out once in the whole suite** (`waited 30.0 s for the requeued task committed by the respawned worker`), and passed alone (6 passed, 55.8 s). A 30 s wait under the whole suite's load. Blocks nothing.
