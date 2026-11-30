# P3 One writer and one reader for files · M

Closes R13, R6, R14, R3, and I-197 (with D at (a)). Blocked by: none. Slices are expanded, then migrated, smallest blast radius first.

**Steps:**
1. **`framework/runner/fileio.py`**, rank 0:
   - `write_atomic(path, text, *, mode=None)`: a per-process and per-thread temporary name, removed on failure;
   - `append_line(path, obj, *, lock=False)`: `O_APPEND`, with an flock when asked;
   - `read_lines(path) -> (rows, skipped)`;
   - `encode(obj)`: JSON, `default=str`.

   `record.write_atomic` becomes `fileio.write_atomic`, and `record`'s name is kept as a re-export until its 29 callers move in this step.
2. **Migrate the hand writers:** `runs._write`, `workdirs.save` (under an flock on `workdirs.toml.lock`, R6), `report_sources:441`, `tools_check:142`, `events.RunLog._compacted`, `plotdoc`'s five sites. `shellrc._write` keeps its own, for the mode and the symlink, but takes the per-process name. `record_snapshot`'s staged folder stays as it is.
3. **The readers:** `record.attempts`, the run-log readers and `library.entries` use `read_lines`. `heimdall log` and `heimdall status` say `(N line(s) not read)` when a line other than the last was bad. `append_attempt` numbers from the last parsed `n` (R3).
4. **I-197:**
   - `runs.queue_lock` is a lock per user (`.queue.<uid>.lock`);
   - `runs.prune` removes `.tmp` files older than a day;
   - the Hub's greeting names `runs_folder().resolve()`.

**Files:** `fileio.py` (new), `runner/__init__.py` (RANKS), `record.py`, `runs.py`, `workdirs.py`, `report_sources.py`, `tools_check.py`, `events.py`, `plotdoc.py`, `shellrc.py`, `library.py`, `house_status.py`, `cli_house.py`; `docs/live/records.md`; tests.

**Seams:**
- a new `tests/runner/test_fileio.py`: a write that fails half-way, a torn line, a bad line in the middle;
- `test_workdirs.py`: two saves at once;
- `test_runs.py`: two users' locks, an old `.tmp` pruned, the greeting resolved.

**Check:** each step's test file, then `python -m pytest -q -m 'not slow'` at the phase's end.

**Fog, researched at the pickup:** whether `plotdoc`'s fixed `.partial` names rely on the drawing lock. Either way, the per-process name is safe.
