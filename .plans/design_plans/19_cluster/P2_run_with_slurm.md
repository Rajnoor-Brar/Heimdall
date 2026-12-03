# P2 · `run --with slurm`, and workers

`heimdall cluster` becomes `heimdall run X --with slurm` (D10); points run in workers that pull them (D13, D19), in the mix the user sets (D4); a submission lives in `runs`, `status`, `log` and `-w` as a local run does. Audit items: S1, S3, S4, A2, A4, A5, A10, C4.

## Context, from the code at `fed075e`

- **A job is already a `heimdall run`:** `--as-configured` plans into the Run as its `point.toml` says (`cli.py:60-68`); an array task names one point (`cluster.py:140-142`, V114).
- **Points are shared by lock today:** `run_point` takes `PointLock` and skips a point another session holds, naming it (`execute.py:486-494`); the lock writes `{host, pid, since}` (`record.py:416`) and the kernel frees it when its process ends.
- **Points at once:** `parallelism = K` runs K points on threads (`execute.py:124-178`); `"auto"` divides `os.cpu_count()` by the costliest point's `cores()` (`execute.py:205-209`): the node, not the allocation (A2).
- **Pause:** `SIGUSR1` stops new points; running ones end (`stopping.py:13`, `session_signals.py:39-51`); the run then waits for `--resume`.
- **The submission's row** in `runs` is `NULL/NULL` and never gets a verdict (C4); `runs -w`, `log` and `-s` do not know it (A4). Three `squeue` parsers (S3).
- **Measured on `hpc`** (05): 300 CPUs and 50 jobs a user; every 8/4 mix capped at 32 cores on the free nodes, 4×8 then 16×2 reached 40; a 16-core job waited 25 min.

## The design

**Spelling:** `heimdall run X [cfg] --with slurm [--plan] [--probe]`; `[run] with = "slurm"` in a machine's or work dir's settings makes it the default there (the login node's `machine.toml`). `heimdall cluster` is a hidden alias until 2027-01-01, printing its new spelling (D10). The table is `[slurm]`, `[cluster]` read as its old name until then (D11).

**The mix** (`[slurm]`):

```toml
[slurm]
cores    = 64          # the most CPUs a submission holds at once, over all its workers
sizes    = [8, 4, 2]   # CPUs a worker asks for, largest first
max_jobs = 50          # the most workers at once (QOS: 50 on hpc); or a table, { 8 = 4 } for a cap a size
time     = "1-00:00:00"
stop_before = "30m"    # D18: SIGUSR1 this long before the time limit
```

By the cap (D4): workers of the first size until its cap, `max_jobs` or `cores` is reached, then the next size; never more workers than the points can keep busy (a worker's slots × workers ≤ incomplete points). `--plan` prints the mix and how it was reached, and a size smaller than a point's `cores()` as a warning (the point runs on fewer CPUs than its threads: slower, same identity).

**A worker** is `heimdall run <A>/<E>/<R> --as-configured` with no point named and `parallelism = SLURM_CPUS_PER_TASK // cores(point)` (at least 1): `"auto"` reads the allocation, not the node (A2), from `$SLURM_CPUS_PER_TASK`: `os.sched_getaffinity` says the whole node on `param`, which does not bind (05, 2026-12-03). Workers share points by `PointLock` (D19): each walks the points in order and skips one another holds. `threads` comes from the plan, never from a worker's size: one identity whatever runs it.

**The chain:** pre (as now) → workers (`afterok:pre`) → finish (`afterany` on every worker). The finish job counts incomplete points; if any, the submission's verdict says how many and that `run --with slurm` again runs only those.

**Ending** (D18): `--signal=B:USR1@<stop_before>`; the job script `exec`s heimdall, so the signal reaches it. In a worker (`HEIMDALL_CLUSTER` set), a pause ends the run once its running points end, rather than waiting.

**In the usual views** (A4, C4): the submission is one registry entry of kind `slurm`; its jobs are in `jobs.toml`. `runs` shows it with its state from one `squeue`/`sacct` call for every submission listed (one parser, S3), and its points' counts from their markers; `status` and `-w` read the markers as for a local run; `log` shows a worker's log; `runs -s` cancels (`scancel`). A login-node note when a local `run` would run heavy work there (A5).

## Checks

- Tests: the mix by the cap for `hpc`'s measured limits (a table of inputs and the workers they give); a worker's `parallelism` from `$SLURM_CPUS_PER_TASK`, with an affinity of the whole node beside it (`param`'s case); two workers on one Run in `forge/scratch/` sharing 6 points without running one twice; the pause ending a worker; the alias's line.
- On `hpc`: the Demo with `sizes = [8, 2]`, `cores = 40`; `heimdall runs` and `-w` while it runs; one worker killed by `scancel`: its point left incomplete and run by `run --with slurm` again.

## Milestone

The Demo on `hpc` as 4×8 + 16×2 workers, watched with `heimdall runs -w`. **Pause here.**

## Not yet specified

- **If `flock` does not hold across nodes** (P1's probe): `PointLock` on that file system takes an `O_EXCL` lock file holding `{host, pid, since, job}`, stale when its job has ended (`sacct`) or its host's pid is gone; the choice is made by the probe's answer, recorded per work dir. Designed at the phase only if the probe says so.
- **A site that kills a user's jobs on a node when one of them ends** (`param`, 05, 2026-12-03: 86 of 86 kills followed a sibling's end on the node; the developer confirms it is the site's way, not a fault). Two ways, chosen at the phase: (a) `[slurm] one_per_node = true`: each worker submitted with `--nodelist` of a node holding none of ours, sized to its free CPUs (`sinfo -N`), largest first; (b) one job of `-n <cores>` spread over the gaps, one `srun` step a node as its worker, so the epilog runs once, at the job's end. (b) needs every CPU free at once; (a) races with other users between `sinfo` and `sbatch`. The probe (round 38) could detect it: two 1-CPU jobs on one node, the first ending early.
- A worker starting a point it cannot finish before `stop_before`: only with I-145's estimates. Until then the point is stopped at the limit and rerun.
