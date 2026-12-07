# P4 · `heimdall log` of a Run with a submission

**Acceptance (re-aimed while planning the step, see Implementation_Notes).** `heimdall log <A>/<E>/<R>` prints the
latest submission's workers' files, each under its name, then the Run's run.jsonl; none refused before the finish job.

**Files.** `cli_house.py` (`cmd_log`, `_workers_logs`, `_play`); tests `test_slurm_watch.py`; `docs/live/slurm-watch.md`.

**Check.** `python -m pytest -q tests/runner/test_slurm_watch.py tests/runner/test_runlog.py`

**Seam.** `cmd_log` on a submission's folder written as its workers write it.

Blocked by: P1

## Log

- 2026-12-07: done. Its test failed on the old runner; the check: 24 passed.
