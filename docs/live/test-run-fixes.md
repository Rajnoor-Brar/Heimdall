---
id: live-test-run-fixes
summary: what the developer's test Runs of 2026-12-23 and 24 found, as it now is; an sbatch whose answer was lost, and the jobs a Run leaves
affects: slurm, slurm-staff, live-runs
---

# What the test Runs found

**Now holds:**
- **An `sbatch` that fails may have queued its job.** Slurm is asked, at once and before each next try, for the job by its comment, `heimdall.<run>.<attempt>.<foreman>`; one found is taken as submitted. While `squeue` does not answer nothing is sent again, and that counts as a try. The launch asks for its overseer's job alike, by its name.
- **At most 8 `sbatch` at once.**
- **A Run's end cancels every job of its names** that is in no row, or whose foreman has not left, with a Warning `slurm.strays`. `heimdall runs -ss` cancels them too.

**No longer holds:** a failed `sbatch` was taken as no job, and sent again after 1, 4 and 16 minutes whatever Slurm had.

**Decisions:**
- **V768** A foreman's job is known to Slurm by its comment, not by a name of its own: the names stay one a size, as a user reads them in `squeue`. Gave up: cancelling the second of two jobs once both are seen, which leaves the cap passed meanwhile.

**Stable pages need:** `slurm-staff`: submission, the end. `slurm`: what `-ss` cancels.
