---
id: live-test-run-fixes
summary: what the developer's test Runs of 2026-12-23 and 24 found, as it now is; an sbatch whose answer was lost, the jobs a Run leaves, and the library shards that points share
affects: slurm, slurm-staff, live-runs, scale
---

# What the test Runs found

**Now holds:**
- **An `sbatch` that fails may have queued its job.** Slurm is asked, at once and before each next try, for the job by its comment, `heimdall.<run>.<attempt>.<foreman>`; one found is taken as submitted. While `squeue` does not answer nothing is sent again, and that counts as a try. The launch asks for its overseer's job alike, by its name.
- **At most 8 `sbatch` at once.**
- **A Run's end cancels every job of its names** that is in no row, or whose foreman has not left, with a Warning `slurm.strays`. `heimdall runs -ss` cancels them too.
- **A library shard is made once.** A worker that has its lock looks again: one made since the launch planned it, by another point or another Run, is taken as it is, with an Info `task.shared`. A `--rerun` makes it again once, being older than that launch.
- **A merge links the library shards it reads** before it starts, whichever Run made them.

**No longer holds:** a failed `sbatch` was taken as no job, and sent again after 1, 4 and 16 minutes whatever Slurm had. A shard that two points share was made by each in turn, over the entry the other's merge might be reading.

**Decisions:**
- **V768** A foreman's job is known to Slurm by its comment, not by a name of its own: the names stay one a size, as a user reads them in `squeue`. Gave up: cancelling the second of two jobs once both are seen, which leaves the cap passed meanwhile.
- **V769** What is shared is settled under the entry's lock, when its worker comes to it. Gave up: one task for a shard that several points need, which would change the graph and still not see another Run's.

**Stable pages need:** `slurm-staff`: submission, the end. `slurm`: what `-ss` cancels. `scale`: a shard shared by points of one Run, and what a merge links.
