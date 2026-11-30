# P4: one writer and one reader for files; I-197 (design P3; R3, R6, R7, R13, R14)

Live doc: `docs/live/records.md`. Now holds: `fileio` as the one writer and reader, and the two exceptions with their reasons; a queue lock for each user; `prune` takes old temporary files; the greeting's registry is resolved. Decision note V466 (`fileio` at rank 0).

## P4.1 `fileio`, and `record.write_atomic` moved into it (S)
- **Acceptance:**
  - `framework/runner/fileio.py`, rank 0 (`__init__.py` RANKS), importing nothing of the runner, holds:
    - `write_atomic(path, text, *, mode=None)`: the temporary file `<name>.<pid>.<thread>.tmp`, removed on any exception, then renamed; `mode` set before the rename;
    - `append_line(path, obj, *, lock=False)`: `O_APPEND`, one `os.write`, an flock when asked;
    - `read_lines(path) -> tuple[list[dict], int]`: each line that parses as a JSON object, and how many did not, a torn last line excepted;
    - `encode(obj) -> str`: `json.dumps(obj, default=str)`.
  - `record.write_atomic` is replaced by `fileio.write_atomic` at its 29 call sites (`grep -rn write_atomic framework`), and the name `record.write_atomic` is gone.
- **Files:** `framework/runner/fileio.py` (new), `__init__.py`, `record.py`, and the 29 call sites' modules; `docs/live/records.md`; `tests/runner/test_fileio.py` (new).
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_fileio.py tests/runner/test_docs.py` then `tests/runner -m 'not slow' -x -q`
- **Seam:** `test_fileio.py`:
  - a write whose `write_text` raises halfway leaves the old file and no `.tmp`;
  - a torn last line is not counted, and a bad middle line is;
  - a `Path` encodes as text.
- **Blocked by:** none.
- **Log:**
  - 2026-11-30, 8fa3a62: unblocked by the developer's order (runner.md's row, with trims; the page at 11,995 bytes). `test_fileio.py` passes (its failure before the module was not recorded); `record.write_atomic` gone from framework and tests; `test_docs` passes.
  - 2026-11-30: was **blocked** (Implementation_Issues). `fileio.py` and `tests/runner/test_fileio.py` are written and uncommitted, `fileio` added to `RANKS` (uncommitted); `test_fileio.py` passes (3), and `test_docs.py`'s rank-table test fails: `runner.md` has no row for it, and a row is a stable page's edit, on a page at its size cap.

## P4.2 The hand writers go through it (M) · R13, R6
- **Acceptance:**
  - `runs._write`, `report_sources.py:441`, `tools_check.py:142`, `events.RunLog._compacted` and `plotdoc`'s five `.partial` sites (`grep -n "\.partial" framework/runner/plotdoc.py`) all call `fileio.write_atomic`. Each keeps its own `False`, pass-over or raise on failure as today.
  - `shellrc._write` keeps its own body for the symlink and the mode, but takes `fileio.write_atomic(…, mode=)`.
  - `record_snapshot`'s staged folder stays as it is.
  - **R6:** `workdirs.save` and each of its read-change-save callers hold an flock on `<Himinbjorg>/workdirs.toml.lock` from the read to the write. That is `workdirs.edit()`, a context manager yielding the entries and saving them.
- **Files:** `framework/runner/runs.py`, `report_sources.py`, `tools_check.py`, `events.py`, `plotdoc.py`, `shellrc.py`, `workdirs.py` and its callers (`grep -rn "workdirs.save\|workdirs.load" framework/runner`); tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_workdirs.py tests/runner/test_runs.py tests/runner/test_runlog.py tests/runner/test_plot.py`
- **Seam:** `test_workdirs.py`: two processes (`multiprocessing`, real) each `recognise` a different work dir at once, and both entries are kept.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-30, 36acca4: the workdirs race test failed first (a shared `.tmp` name, and 30 of 50 entries kept); `workdirs.edit()` holds the lock from the read to the write. The hand writers call `fileio.write_atomic`. Its check passed.
  - 2026-11-30: blocked by P4.1. Found: `shellrc` is loaded by its path from `recipes/build_stack.py`, so it keeps its own writer (Implementation_Notes).

## P4.3 The readers say what they passed over; attempts number by `n` (S) · R14, R3
- **Acceptance:**
  - `record.attempts`, `library.entries` and the run-log readers (`cli_house` `heimdall log`, `watch --file`, `events.last_run`) read through `fileio.read_lines`.
  - `heimdall log` and `heimdall status`'s point view say `(<N> line(s) of <file> not read)` when N > 0.
  - `record.append_attempt` numbers the new attempt as the last parsed `n` + 1, or 1.
- **Files:** `framework/runner/record.py`, `library.py`, `cli_house.py`, `watch.py`, `events.py`, `house_status.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_attempts.py tests/runner/test_library.py tests/runner/test_runlog.py tests/runner/test_house.py`
- **Seam:** an `attempts.jsonl` with a bad middle line: the next attempt's `n` follows the last good one, and `heimdall status` says one line was not read.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-30, 844aea7: the attempts test was written with the code; its first failure was not recorded. `record.read_attempts`; `heimdall log` and `show`'s point view say the lines not read. `events.last_run` and `watch --file` keep their own readers: one needs byte offsets, the other reads a growing file a chunk at a time (in records.md). Its check passed.
  - 2026-11-30: blocked by P4.1.

## P4.4 I-197: a lock for each user, old temporary files pruned, the greeting resolved (S) · R7
- **Acceptance:**
  - `runs.queue_lock` locks `<runs>/.queue.<uid>.lock`.
  - `runs.prune` removes `*.tmp` files in the registry older than a day.
  - `Hub`'s greeting names `str(runs_folder().resolve())`.
- **Files:** `framework/runner/runs.py`, `events.py`; tests.
- **Check:** `python -m pytest -q -p no:cacheprovider tests/runner/test_runs.py tests/runner/test_detach.py`
- **Seam:** `test_runs.py`:
  - the lock's file name has the uid;
  - a `.tmp` two days old is pruned and a fresh one kept;
  - the greeting of a hub made under a relative `HEIMDALL_RUNS` is absolute.
- **Blocked by:** P4.1.
- **Log:**
  - 2026-11-30, 15bf0f7: the test was written with the code; its first failure was not recorded. `runs.lock_file(where)`, `prune`'s day-old `*.tmp` (this user's), the greeting resolved. Its check passed.
  - 2026-11-30: blocked by P4.1.

**At P4's end:** ruff, mypy, and the fast suite (00_Plan).
