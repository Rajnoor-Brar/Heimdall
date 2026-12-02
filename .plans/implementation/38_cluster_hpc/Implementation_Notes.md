# Round 38: implementation notes

Each decision made off the plan: its date, step, why and where.

- 2026-12-02, P2.1: `cluster.submissions` matches a `jobs.toml` by its `configuration` key **and** its `config` (the errand file's path), not the key alone: two errand files sharing `[errand].name` in one Assignment would otherwise see each other's submissions. In the live doc's V510.
- 2026-12-02, P2.1: a Run given by name is found with `record_of(..., need_snapshot=False)`: a submission's Run always has its config/, and the snapshot is not what is read.
- 2026-12-02, P4.1: pixi's Python is reached through a wrapper the bootstrap writes, `<Himinbjorg>/forge/pixi/bin/bootstrap-python` (pixi's env, then `pixi exec --spec python=3.12 -- python "$@"`), so the search's checks and the Slurm job's line treat it as any Python path. The live doc's V513.
- 2026-12-02, P4.1: the tests run the script in a copy of `recipes/` whose `base.toml` pins the test's own pixi archive (the script finds its repo by its own place); `HEIMDALL_BOOTSTRAP_PIXI_URL` is used against the real pin, for the wrong-sha256 refusal.
- 2026-12-02, P4.2: the build's cores in a job are left to `build_stack.py`'s `cores = 0` (the job's CPU affinity); nothing is added to the build's arguments. `root_cores = 0` counts the node's free memory, not the job's share: at most `cores`, so at most N, but N ROOT compilers may want more memory than a job's default. Watch at P6.3.
- 2026-12-02, P5.2: the option is `--probe-wait MIN`, not `--wait MIN`: `[heimdall] wait = true` (a preference of `run`) is applied to every command that has a `wait` option (`cli_parse.heimdall_flags`), so a cluster `--wait` would take it, or refuse it. The module's own `probe --wait MIN` keeps the plan's name. The live doc's V515.
- 2026-12-02, P5.1: each check runs on both sides (the network and the fifo on the login node too), and rows that differ by design (host, the CPUs, free space) read `differs, by design`. The live doc's V514.
- 2026-12-02, P5.1: `$HEIMDALL_PROBE_HOSTS` (`name=url,…`) replaces the hosts reached, the tests' seam: no test reaches the network.
- 2026-12-02, P5.1: `OPTIONS` (a `[cluster]` key → its `sbatch` option) moved from `cluster.py` to `cluster_probe.py`, which `cluster.py` imports: one owner, and the probe cannot import `cluster.py` (it needs the stack's `tomli_w`).
- 2026-12-02, P5.1: `docs/stable/internals/runner.md`'s rank table names `cluster_probe.py` in `cluster.py`'s row: `test_docs.test_the_rank_table_is_the_runners` holds the table to `RANKS`, so a new module cannot land without it. The row was reworded to stay under the page's 12000-byte cap. A stable page edited without an order to crystallise: the one cell a test requires.
