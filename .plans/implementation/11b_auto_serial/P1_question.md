# Phase 1 · The question

### Step 1.1 · `serials.approve`, the flags, `remove_points` (M) ⏸
- **Acceptance:** R1–R5. With a fake TTY stdin, `o`, `n` and `q` each do what Functional §2a's table says; only more, or only fewer, gives one list; a pipe without a flag takes a new serial and logs it; `--overwrite` and `--new-serial` answer it anywhere, refused together; `--detach` and `--queued-to` ask before they return; a sweep asks each in turn, `q` cancels it; a removed pooled point leaves its library entry and no mention in the Run (`points.json`, `config/`, the links); a removed own point leaves nothing; a worker given an answer for a Run that changed refuses. 11a's R7 line is gone.
- **Files:** `framework/runner/serials.py` (`approve`, `remove_points`), `framework/runner/library.py` (`unlink`), the module holding 12's `configure` (`cli.py` or `configure.py`), `framework/runner/cli.py` (the run parser), `docs/live/auto-serial.md`; `tests/runner/test_serials.py`, `tests/integration/test_library_share.py`, `tests/integration/test_detached_runs.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_serials.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_library_share.py`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py`
- **Blocked by:** 0.1.
- **⏸** the prompt for A3's configuration against a scratch Run of fewer points, captured under `script -qc` (or the function's output), in this log.

## Log
