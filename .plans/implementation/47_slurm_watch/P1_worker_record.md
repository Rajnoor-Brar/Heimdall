# P1 · A worker's own record

**Acceptance.** A worker (its script exports `HEIMDALL_SLURM_WORKER=<label>` and `HEIMDALL_SUBMISSION`) writes its run log
to `<submission>/events/<label>-<job>_<task>.jsonl`, never rotated, cut or compacted; the Run's `run.jsonl` and `log/`
untouched by workers; only the finish job ends the registry entry.

**Files.** `cluster.py` (script, ended), `cluster_watch.py` (worker_log), `events.py` (RunLog's `rotate`), `session.py`
(`_listeners`); tests `test_slurm_workers.py`, `test_slurm_views.py`, `test_cluster.py`; `docs/live/slurm-watch.md`.

**Check.** `python -m pytest -q tests/runner/test_slurm_workers.py tests/runner/test_cluster.py tests/runner/test_slurm_views.py tests/runner/test_runlog.py`

**Seam.** Two worker processes as their scripts run them (`test_slurm_workers.worker`), with Slurm's job and task ids.

Blocked by: P0

## Log
- 2026-12-07: done. Its two new tests failed on the old runner; the check with test_docs, test_sizes and test_image: 910 passed. test_slurm_views' finish-script test changed with the rule it pinned (only the finish job knew its submission).
