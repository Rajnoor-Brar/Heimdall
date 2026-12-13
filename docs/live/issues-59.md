---
id: live-issues-59
summary: round 59's fixes of the accumulated issues (2026-12-13): cores in a Slurm job, and what each fix changes for a reader
affects: run, cluster
issue: I-257
code: framework/runner/paths.py
---

# Round 59: the accumulated issues

## Now holds

- **The cores a process may use** (`paths.usable_cores`) in a Slurm job are the smaller of `$SLURM_CPUS_PER_TASK` and the process's affinity, so a `taskset` inside a job is heard; a site that binds no affinity still gives the allocation (I-257).

## Decisions

## Stable pages need
