# P4 The Recorder merges into a fresh read · S

Closes R5. Blocked by: P3.

**Acceptance:**
- `Recorder._write_locked` reads the entry again before each write and puts only its own keys (`progress()`) over it, so nothing another writer put there is written back as it was.
- `runs.update` on an entry whose `pid` is alive and not this process writes only fields named in `runs.FOREIGN_FIELDS`. That list is the fields another process may set on a live entry today: none, since `resumed_by` and `forgotten` are written on entries whose worker has gone. Any other field is refused with a `HeimdallError`, so the next writer added has to name itself.

**Files:** `runs_recorder.py`, `runs.py`, `docs/live/records.md`; tests.

**Seams:** `tests/runner/test_runs.py`: a field written while a Recorder runs survives its next tick; a foreign write of another field to a live entry is refused.

**Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runs.py tests/runner/test_runlog.py`.

**Cost:** one more read of a small file every 2 s, at most, for each live run.
