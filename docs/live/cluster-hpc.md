---
id: live-cluster-hpc
summary: heimdall cluster safe on a real Slurm site: refusals, a guard that fails closed, status from the record, cores = 0, the CPU line, the bootstrap, the probe
affects: cluster, scale
---

# The cluster, safe on a real site

## Now holds

- **`threads = 0` is refused** by `heimdall cluster`, at `--plan` too (`cluster.identity_refusals`): 0 means every core of the machine that plans, which on a cluster is the login node's count, and `threads` is in each point's identity. `Configuration.threads_auto` is true when the inherited `threads` is 0 or a `threads` quantity the configuration varies or fixes holds a 0 (`config.py`); the resolved number cannot say so. `heimdall run` is unchanged.
- **`[cluster] image` is refused** in the same place: a job in an image runs the image's binaries, but the plan hashed this machine's. The hint: plan on the image's own login shell (`gjallarhorn --image NAME`). `cluster.script` keeps its image branch for design 19's P3.
- **The guard fails closed.** `cluster.active` reads a nonzero `squeue` as "ended" only when it says `Invalid job id`; any other failure raises `squeue failed: …`. A previous submission with jobs and no `squeue` on PATH is refused too. `heimdall cluster … --force` skips the guard, prints `--force: the previous submission's jobs were not checked`, and records `forced = true`.
- **`jobs.toml` is written before the first `sbatch`** (`state = "submitting"`, `jobs = {}`), rewritten after each `sbatch` with the ids so far, and ends `state = "submitted"`; a chain cancelled after a failed `sbatch` ends `state = "failed"` with the ids it had. A process that dies mid-chain leaves a record the guard reads.

## No longer holds

- A failing `squeue` no longer reads as "the previous jobs ended long ago", and a missing `squeue` no longer skips the guard.
- `[cluster] image` no longer writes an Apptainer job script; the stable page's image section waits for design 19's P3.

## Decisions

- **V508** `threads = 0` and `[cluster] image` are refused at `--plan` as at a submission: the plan is where a user learns what a submission would do (D8, D9). Gave up: refusing at submission only.
- **V509** The guard's escape is `--force`, said and recorded in `jobs.toml`, so a site whose `squeue` is broken can still be used knowingly. Gave up: a guard that passes when `squeue` fails.

## Stable pages need

- setup/cluster.md: the two refusals; the guard, `--force` and `jobs.toml`'s `state` and `forced`.
