---
id: live-overhaul-old-runs
summary: what of a work dir made before the overhaul the new tree refuses, and how each is changed
affects: errand-file, scale
issue: I-300
---

# Work dirs made before the overhaul

## Now holds

- `parallelism` is refused, in an errand file and in a Run's snapshot. It said two things, each now a key of its own:

  | Old | New |
  |---|---|
  | `[errand] parallelism = K`, or `"auto"` | `[local] workers = K`, or `"auto"` |
  | `[cfgs.<name>] parallelism = K` | `[cfgs.<name>.local] workers = K` |
  | the cores a Slurm job had by it | `[slurm] sizes` |

  It is in no identity: changing it reruns nothing.

## No longer holds

- One key for the workers here and the cores of a Slurm job.

## Stable pages need

- `errand-file`, `scale`: `parallelism` gone, the two keys above.
