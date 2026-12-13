---
id: live-issues-59
summary: round 59's fixes of the accumulated issues (2026-12-13): cores in a Slurm job, an errand's Run rows, and what each fix changes for a reader
affects: slurm, rank, plots-across, plots, housekeeping
issue: I-257, I-154, design 29 D4, I-194, I-172, I-210
code: framework/runner/paths.py, framework/runner/rankcmd.py, framework/runner/cluster.py, framework/runner/record_snapshot.py, framework/runner/cli_plot.py, framework/runner/cli_house.py
---

# Round 59: the accumulated issues

## Now holds

- **The cores a process may use** (`paths.usable_cores`) in a Slurm job are the smaller of `$SLURM_CPUS_PER_TASK` and the process's affinity, so a `taskset` inside a job is heard; a site that binds no affinity still gives the allocation (I-257).
- **`rank <A>/<E>`**, a row an errand's Run: the Run's loss and its best point are over its passing points; a vetoed point (`gates = true`) is counted in a `vetoed` column (JSON: `vetoed`) and is never a Run's best (I-154).
- **A Slurm job's script** writes `$HIMINBJORG`, the loader it sources and each root variable (`HEIMDALL_RECORDS`, …) resolved (`cluster.real`), as it writes the work dir: a node that mounts only the real path (no `/home/<user>` link to `/users/home/<user>`) finds them (design 29 D4).
- **A Run's mark before round 10**, a `tag` file in `records/<A>/<E>/<R>/` or a `tag` label in its `mark` file, is refused when read, naming the file: it was lost unsaid. `tag` is no label's name (I-194).
- **`plot <A>/<E>/<R>` naming no Run**, or a `results/…/<R>/plot.toml` that is not there, says `no Run <A>/<E>/<R>` and names the errand's Runs nearest it (else all of them, else `heimdall utils ls <A>/<E>`), never a missing errand file (I-172).
- **`u-lib reinstate`** refuses a work dir whose `reports/<A>/` holds anything, as its `records/<A>/` and `results/<A>/`, naming each: an archive's report is never merged over one there (I-210, the developer's choice 2026-12-13).

## Decisions

## Stable pages need
