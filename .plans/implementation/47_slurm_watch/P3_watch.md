# P3 · `heimdall runs -w` on a submission

**Acceptance.** `heimdall runs -w JOB|<A>/<E>/<R>` (and `heimdall watch`) on a submission follows every worker's file,
new ones too, into one view, the workers kept apart; a line a minute of Slurm's word and the totals; it leaves when the
finish job has ended the entry; Ctrl-C leaves the jobs running.

**Files.** `cluster_watch.py` (`follow_submission`, `slurm_said`), `cli_runs.py` (`watch_named`); tests
`test_slurm_watch.py`; `docs/live/slurm-watch.md`.

**Check.** `python -m pytest -q tests/runner/test_slurm_watch.py tests/runner/test_cluster.py tests/runner/test_runs.py`;
by hand on hpc once it has pulled (P6).

**Seam.** The follower on a submission's folder, a thread writing a second worker's file and then ending the entry.

Blocked by: P2

## Log

- 2026-12-07: done. Its two tests failed on the old runner. The plain view seen once: a title, the header, a block a
  shard naming its worker (`── a, shard r1 (workers-2-301_1): a/shards/r1 ──`), the end line.
