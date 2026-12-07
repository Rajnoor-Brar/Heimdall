# P0 · `heimdall run` keeps to running

**Acceptance.** `heimdall run` has no `--status`, `--cancel`, `--sync`, `--probe`, `--probe-wait` (argparse errors).
`heimdall runs JOB` on a submission prints its block, then its submission's status (`cluster.status`).
`heimdall runs <A>/<E>/<R>` (or a path into it) does the same for the Run's latest submission, with or without a
registry entry. `heimdall runs --sync JOB|<A>/<E>/<R>` sends it (`site.sync`). `heimdall sites --probe [--probe-wait MIN]`
probes here; `heimdall sites SITE --probe` runs `heimdall sites --probe` in the twin. The sync job's script runs
`heimdall runs --sync <Run>`. Every hint and doc naming the old forms names the new.

**Files.** `cli_parse.py`, `cli.py`, `cli_runs.py`, `cli_house.py`, `cluster.py`, `cluster_probe.py`, `session_plan.py`,
`session_jobs.py`, `house_status.py`, `site.py`, `schema/run.toml`; tests `test_cluster.py`, `test_sync.py`,
`test_cluster_probe.py`, `test_image.py`, `test_one_cli.py`; `docs/live/sites.md`.

**Check.** `python -m pytest -q tests/runner/test_cluster.py tests/runner/test_sync.py tests/runner/test_cluster_probe.py tests/runner/test_image.py tests/runner/test_one_cli.py tests/runner/test_flags.py`

**Seam.** The CLI, through the fixture work dir and the fake `sbatch`/`squeue` of `test_cluster.py`.

Blocked by: —

## Log
- 2026-12-07: done. The new runs tests failed on the old runner (4 failed); the check passes, with test_sizes, test_docs,
  test_runs and test_complete: 1096 passed. Off the plan: `heimdall utils sites --probe` (sites is a utils command),
  the module `cluster_watch.py` (cli_runs.py's cap), named in the stable rank table's CLI row (allowed by the user).
