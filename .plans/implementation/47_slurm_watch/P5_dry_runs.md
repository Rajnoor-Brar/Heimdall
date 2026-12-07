# P5 · Dry runs keep no serial

**Acceptance.** Two dry runs then a real one of a configuration with no Run leave one Run, `01_<label>`, its mark gone,
no "no recorded baseline" line said.

**Files.** `tools_point.py` (`DRY`, `dry_run`), `serials.py` (`choose`), `cluster.py` (`submit`), `record_snapshot.py`
(`write_given`); tests `test_cluster.py`; `docs/live/slurm-watch.md`.

**Check.** `python -m pytest -q tests/runner/test_cluster.py tests/runner/test_serials.py tests/runner/test_slurm_workers.py`

**Seam.** The CLI on the fixture work dir, its errand with no fixed serial.

Blocked by: —

## Log

- 2026-12-07: done. Its test failed on the old runner; the check with the serial, configure and worker tests: 124 passed.
