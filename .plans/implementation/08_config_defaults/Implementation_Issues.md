# Implementation issues

Each finding left open: its output and what it blocks.
- **2026-11-15 · 2.3 · `tests/integration`'s unmarked tests are in neither suite the rounds run:** `tests/runner -m 'not slow'` leaves the folder out, and `-m slow` takes only the marked. 61 of `test_plot_stage.py`'s tests ran in no round's check; one golden (05b's header words) had gone stale there unseen. Worth a suite of its own in docs/rules/work.md's round end, or the fast suite from the root (`-m 'not slow'`, ~25 min more).
