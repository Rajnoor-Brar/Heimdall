# P5 · `run --with slurm`: workers (design 19 P2)

The design is [19 P2](../../design_plans/19_cluster/P2_run_with_slurm.md) § The design: the mix, a worker, one job a node, the chain, ending. Round 45's `demand(plan, P)` sizes a worker.

**P5.1 The mix** (M).
- `[slurm] cores`, `sizes`, `max_jobs` (an int or a table by size), `time`, `stop_before`.
- By the cap (D4): the largest size first, until its cap, `max_jobs` or `cores` is reached; never more slots than incomplete shards.
- `--plan` prints the mix and how it was reached, and warns when a size is below a shard's `demand(plan, 1)`.
- `sizes = [c]` is today's array (D13).
- Acceptance: the table of `hpc`'s measured limits from 19 P2 § Checks gives 4×8 + 16×2 at `cores = 40`.
- Check: `python -m pytest -q tests/runner/test_slurm_workers.py -k mix`.

**P5.2 A worker** (M).
- A worker is `heimdall run <A>/<E>/<R> --as-configured` with no point named.
- Its parallelism is the largest P with `demand(plan, P)` ≤ `$SLURM_CPUS_PER_TASK`, at least 1. It is read from the variable, not affinity (`param` binds no affinity, 05).
- It walks the shards in order and skips those another holds (D19), merging as P4.2 does.
- Under `HEIMDALL_CLUSTER`, a pause (D18's `SIGUSR1`) ends it once its running shards end.
- Acceptance:
  - two workers on one Run in `forge/scratch/` share 6 shards, none run twice, every point merged once;
  - the pause ends a worker;
  - `SLURM_CPUS_PER_TASK = 8` beside an affinity of 64 gives P from 8.
- Check: `python -m pytest -q tests/runner/test_slurm_workers.py -k worker`.

**P5.3 One job a node: `spread`** (S). `[slurm] spread = true`, as 19 P2 says: `sinfo -N`, our own nodes left out, `--nodelist` and `--cpus-per-task` a gap, largest first; `--plan` says it is a snapshot.
- Check: `python -m pytest -q tests/runner/test_slurm_workers.py -k spread` (stub `sinfo` and `squeue` with `param`'s measured gaps: 24, 23, 17, 15, 9, 9, 1 → 6 workers, 97 CPUs).

**P5.4 The chain and ending** (S).
- pre → workers (`afterok:pre`) → finish (`afterany` on every worker). The finish job runs `merge_left`, then combine-free post, plot and stats, and counts incomplete points into the verdict.
- `--signal=B:USR1@<stop_before>`; the script `exec`s heimdall.
- `jobs.toml` holds the workers' ids.
- `--status` and `--cancel` read it (one parser, S3).
- Check: `python -m pytest -q tests/runner/test_cluster.py tests/integration/test_cluster_emulated.py`.

Files: `cluster.py` (split if it passes the size cap: `cluster_mix.py`), `execute.py` (the worker's walk), `session_signals.py`, `stopping.py`, the schema (own hunks), `tests/runner/test_slurm_workers.py` (new). Blocked by: P4.

Log:
- 2026-12-06 P5 done: workers in place of the points array (`cluster.submit`): the mix by the cap (`mix`, `max_jobs`, `slots`), one a node (`spread`), `stop_before` as `--signal=B:USR1@…`, the finish `afterany` on every worker; a worker's parallelism from `$SLURM_CPUS_PER_TASK` (`paths.usable_cores`, `session_plan`); `merge_left` first in the combine stage; `--status` by worker task (V575). Off the plan (Notes): the `cores = 40` acceptance follows D4's cap; a worker's `--rerun` is `--rerun-since`. Check: test_slurm_workers (14, new: mix, worker, spread), test_cluster (63, 12 rewritten for workers), test_cluster_emulated (1), test_shards_run, test_shards_plan, test_imports, test_sizes, test_parallel: 148 passed.
