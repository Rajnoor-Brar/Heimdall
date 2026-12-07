# P2 · A submission's progress

**Acceptance.** `cluster_watch.progress(folder)`: points, shards and events done of their totals, the rate, the ETA, the
running units; `jobs.toml` records each unit's events; `heimdall runs JOB|<A>/<E>/<R>` prints it under the state; the
listing counts shards by markers alone.

**Files.** `cluster_watch.py`, `cluster.py` (the record's `units`), `cli_runs.py`, `house_status.py`; tests
`test_slurm_watch.py`, `test_cluster.py`; `docs/live/slurm-watch.md`.

**Check.** `python -m pytest -q tests/runner/test_slurm_watch.py tests/runner/test_cluster.py tests/runner/test_slurm_views.py`

**Seam.** A submission's folder written as submit and its workers write it; the CLI for the listing and the block.

Blocked by: P1

## Log

- 2026-12-07: done. Its tests failed on the old runner (5). Found on the way: the events count first trusted any marker,
  while a point's count checks its identity (`test_status_counts_a_marker_of_another_identity_as_not_complete` caught
  it); a whole point is now judged by its identity, a shard by its marker (no shard identity is recorded).
