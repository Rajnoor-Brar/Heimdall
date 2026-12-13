---
id: live-issues-59
summary: round 59's fixes of the accumulated issues (2026-12-13): cores in a Slurm job, an errand's Run rows, and what each fix changes for a reader
affects: slurm, rank, plots-across
issue: I-257, I-154, design 29 D4, I-194
code: framework/runner/paths.py, framework/runner/rankcmd.py, framework/runner/cluster.py, framework/runner/record_snapshot.py
---

# Round 59: the accumulated issues

## Now holds

- **The cores a process may use** (`paths.usable_cores`) in a Slurm job are the smaller of `$SLURM_CPUS_PER_TASK` and the process's affinity, so a `taskset` inside a job is heard; a site that binds no affinity still gives the allocation (I-257).
- **`rank <A>/<E>`**, a row an errand's Run: the Run's loss and its best point are over its passing points; a vetoed point (`gates = true`) is counted in a `vetoed` column (JSON: `vetoed`) and is never a Run's best (I-154).
- **A Slurm job's script** writes `$HIMINBJORG`, the loader it sources and each root variable (`HEIMDALL_RECORDS`, …) resolved (`cluster.real`), as it writes the work dir: a node that mounts only the real path (no `/home/<user>` link to `/users/home/<user>`) finds them (design 29 D4).
- **A Run's mark before round 10**, a `tag` file in `records/<A>/<E>/<R>/` or a `tag` label in its `mark` file, is refused when read, naming the file: it was lost unsaid. `tag` is no label's name (I-194).

## Decisions

## Stable pages need
