# P1 · The point level: `live.json`

Blocked by: none. Size: M. Verified when: a point run in a test leaves its `live.json` while running and none after; `attempts.jsonl` unchanged.

**1.1 The holder written before the lock is seen (S).** `PointLock.acquire` (`record.py:409-426`) writes the holder to a temp file and renames it beside the lock once the `flock` is had, and `holder` (`record.py:436`) reads that file, so no reader finds it empty. Acceptance: no `pid ? on ?` in a test of two threads racing one lock. Check: `python -m pytest -q tests/runner/test_record*.py -k holder`. Seam: `record.holder`.

**1.2 `live.json` (M).** The point thread folds its tools' `ToolState`s (`status.py`) into `points/<p>/live.json` every `[runs] live_every` seconds (default 5), overwritten whole; deleted when the point ends, before its `attempts.jsonl` line. Its count and rate are its slowest tool's; a unit with no count gives its phase. Files: `execute.py` (`run_group`, `_run_point`), `status.py`, `fileio.py`. Check: `python -m pytest -q tests/runner/test_execute*.py tests/runner/test_status*.py`. Seam: `execute.run_point` with a fake tool printing progress.

**1.3 Progress in history sampled (S).** A point's progress events go to the job's log at most a line a minute (the last one kept); the in-memory state is unchanged. Files: `status.py` (Reader's emit), `events.py`. Check: as 1.2, and `tests/runner/test_events*.py`.
