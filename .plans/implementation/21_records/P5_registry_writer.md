# P5: the Recorder merges into a fresh read (design P4; R5)

Live doc: `docs/live/records.md`. Now holds: the registry's one-writer rule and its exception (`take_over`, over its client's entry); the Recorder writes only its own keys over a fresh read.

## P5.1 A fresh read under each write (XS)
- **Acceptance:**
  - `Recorder._write_locked` reads the entry (`runs._entry_dict`) at each write and puts `progress()` over it. `_kept` is gone.
  - A read that finds nothing (a read-only root, or an entry pruned) stops the Recorder writing, as today's first read does.
- **Files:** `framework/runner/runs_recorder.py`; `docs/live/records.md`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runs.py tests/runner/test_runlog.py`
- **Seam:** `test_runs.py`: a Recorder writes, `runs.update(id, held=True)` from outside, the Recorder writes again, and `held` is still there.
- **Blocked by:** P4.1 (its writer).
- **Log:**
  - 2026-11-30, 3f1a2be: the test (a field `runs.update` sets meanwhile is kept) was written with the code; its first failure was not recorded. `_write_locked` reads `_entry_dict` fresh at each write; `_kept` gone. Its check passed.
  - 2026-11-30: blocked by P4.1.
