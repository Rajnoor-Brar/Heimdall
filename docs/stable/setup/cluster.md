---
id: cluster
summary: Heimdall on a cluster without sudo: an image or a user-space build, filesystems, what has been proven
code: framework/runner/cluster.py, framework/runner/image.py
---

# On a cluster

| Way | When | How |
|---|---|---|
| **A. An image** (preferred) | Apptainer or Singularity is installed | build elsewhere ([images](images.md)), copy the `.sif` over |
| B. A user-space build | no Apptainer | the conda base brings compilers and libraries with no sudo: `git`, `python3` ≥ 3.11 (`module load python/3.11`), glibc ≥ 2.28; `graphics=OFF`; `geant4_data=OFF` with no network on the build node |

`heimdall cluster` configures every point on the login node, outside any image (there is no `sbatch` inside it), so Slurm through an image still needs Way B's environment on the login node. A submission is refused before anything is written (no `sbatch`, the last submission's jobs still pending or running), then its Run's `config/` and its entry are written before `sbatch`; each job runs `heimdall run <A>/<E>/<R> --as-configured`, what was submitted, so an edit to the config after it reaches no job. `[cluster] image` moves only the jobs. Module lines go in `setup_extra`. Using it: [scale](../guide/scale.md).

- **Filesystems:** `records/`, with `.complete` markers and logs, stays on the shared filesystem, as the finish job reads it. FIFOs, and the `flock` of the prepare caches, the points library and a Run's drawing, work on NFSv4 and Lustre mounted with `flock`; with `localflock` or old NFS a lock holds on one node only, and `heimdall cluster` says so once when a configuration pools. One refusing `mkfifo` fails the point at its start: use files for that chain.
- **The nodes run the login node's binaries:** same OS and architecture.
- **`$HEIMDALL` shared by several users:** read-only for them, each with their own work dirs.
- **`heimdall runs -w JOB|<A>/<E>/<R>`** follows a submission from its login node: its workers' events, Slurm's word and the progress. `heimdall runs` lists submissions. A detached `heimdall run` is refused in a Slurm job, and ends with an `salloc` allocation.
- **Another batch system** (HTCondor, PBS): not yet. Submit a script that runs `heimdall run` inside one allocation, sized with `-D errand.threads=$SLURM_CPUS_PER_TASK`.
- **Keeping it current:** Heimdall and the stack, on a native site and on an image site: [updates](updates.md).

**Proven so far:** `heimdall cluster` has run against an emulated Slurm only, and Way B has never run. Expect a failure per missing library.
