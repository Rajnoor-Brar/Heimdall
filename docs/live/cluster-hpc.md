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
- **`--status` and `--cancel` read the record, never a plan** (`cli._cluster_record`). A Run named `<A>/<E>/<R>` (or a path into its records or results) gives its own submissions (`cluster.submissions_of`); an errand file gives each configuration's, every Run of `records/<A>/<run_folder or name>/` whose `cluster/<stamp>/jobs.toml` names that configuration and that errand file (`cluster.submissions`), the latest by stamp. An errand edited since (a new baseline, a new Run) still finds them. An errand that no longer loads is refused with the hint `name the Run instead: heimdall cluster <A>/<E>/<R> --status`. A `--plan`'s folder has no `jobs.toml`, so it is never found.
- **A point's state in `--status`** is its record's: complete when `points/<name>/.complete` (through a library link) holds what `config/<name>/point.toml` recorded, its library key (point.toml keeps its first 16 characters) or else its identity (`cluster.recorded_complete`). The totals count the Run's recorded points, not a plan's; a submitted point with no `point.toml` any more says `not in the Run any more`.
- **A tool's `cores = 0` counts no core** (`[tool.cores]` `min = 0`; `Tool.cores` is None when unset, estimated as before). A point still counts at least 1. The count is `execute.cores_parts`: the busiest group's tools, each `(tag, count, why)` with why `threads`, `cores = N`, `threads + 1` or `one`; `execute.cores` sums it, and feeds `parallelism = "auto"`, the crowded warning and a cluster job's CPUs alike.
- **The CPUs each job asks for are printed with how they were reached** (`cluster.cpus`), at `--plan` and at a submission: `points: 4 CPUs ([cluster] cpus)`, `pre: 2 CPUs ([cluster.pre] cpus)`, `finish: 1 CPU (the finish job's default)`, or, with no `cpus` set, `points: 4 CPUs: the busiest point's busiest group, pythia 4 (threads) + yoda 0 (cores = 0) + rivet 1 (one)`.
- **Where a site's line goes:** a line the login shell needs and every Heimdall shell too, or a module Heimdall's own build needs, goes in the stack's `setup_extra` (written to `<Himinbjorg>/machine.sh`, sourced by `gjallarhorn.sh` in every shell and every job); a line only a job needs, before Heimdall loads on a node, or a module the nodes lack, goes in `[cluster] setup`.
- **Another batch system** (HTCondor, PBS): run `heimdall run` inside one allocation with a fixed `threads` and the allocation's CPUs set to match. Never `threads=$SLURM_CPUS_PER_TASK`: `threads` is in each point's identity, so allocations of different sizes would never reuse a point.
- **`recipes/bootstrap.sh`** (POSIX `sh`) finds a Python that runs `build_stack.py`, then runs it: the first that is ≥ 3.9 (with `tomli` below 3.11) of `$HEIMDALL_PYTHON`; `python3.14` … `python3.9`, then `python3`, on PATH; each `--module NAME` loaded (`module` sourced from `$MODULESHOME/init/sh` when undefined), then PATH again; else pixi's Python 3.12, pixi fetched as `recipes/base.toml`'s `[pixi]` pins it (release, url, sha256 checked) into `<Himinbjorg>/forge/pixi/`, its archive in `forge/downloads/`, where `build_stack.py` then finds it. It says which it took and why each before failed (`python3: 3.6.8, below 3.9`). On a site with no Python 3.9: `sh recipes/bootstrap.sh`; with one in Spack or a module: `sh recipes/bootstrap.sh --module NAME`. Build arguments follow, after `--` when one could be read as the script's.
- **`bootstrap.sh --slurm --time T [--partition P] [--account A] [--cpus N]`** writes `<Himinbjorg>/forge/bootstrap-<stamp>.sbatch` (`--cpus-per-task` N, default 8; never `--mem`; the module the Python came with loaded), submits it with `sbatch --parsable`, and prints the job id and its log, `forge/logs/bootstrap-<id>.log`. In the job, `build_stack.py`'s `cores = 0` counts the job's CPUs (its affinity), so it never runs more than N compilers.

## No longer holds

- A failing `squeue` no longer reads as "the previous jobs ended long ago", and a missing `squeue` no longer skips the guard.
- `[cluster] image` no longer writes an Apptainer job script; the stable page's image section waits for design 19's P3.

## Decisions

- **V508** `threads = 0` and `[cluster] image` are refused at `--plan` as at a submission: the plan is where a user learns what a submission would do (D8, D9). Gave up: refusing at submission only.
- **V509** The guard's escape is `--force`, said and recorded in `jobs.toml`, so a site whose `squeue` is broken can still be used knowingly. Gave up: a guard that passes when `squeue` fails.
- **V510** `--status` and `--cancel` find a submission from `jobs.toml` and a point's state from `point.toml` and `.complete`, so neither plans: an edit to the errand since cannot hide its submission. A submission matches by its configuration key and its errand file's path both. Gave up: planning again (the Run an auto-serial errand chooses changes with its baseline); matching by the key alone (two errand files of one name in one Assignment).
- **V511** A tool's `cores = 0` counts no core and an unset one is estimated, so a negligible tool (a yoda merge) need not widen every job by one CPU. Gave up: `0` meaning "estimated".
- **V512** A cluster job's CPUs are printed with their source at `--plan` and at a submission: a user sees why a job asks for 5 when they expected 4.
- **V513** The bootstrap finds pixi through the build's own pin and places, so `build_stack.py` finds pixi already fetched; pixi's Python is reached through a small wrapper, `forge/pixi/bin/bootstrap-python`, so a Slurm job runs the same line. Gave up: a second pin; `eval` of a multi-word Python.

## Stable pages need

- setup/cluster.md: the two refusals; the guard, `--force` and `jobs.toml`'s `state` and `forced`; `--status` and `--cancel` from the record, by a Run's name too; D2's rule (`setup_extra` against `[cluster] setup`); D3's advice for another batch system replaced (a fixed `threads`, never `$SLURM_CPUS_PER_TASK`); the CPU line; D4's "Proven so far", rewritten from P6's results; the bootstrap's line on a site with no Python 3.9 (`sh recipes/bootstrap.sh`, `--module`, `--slurm`).
- reference (generated): `[tool.cores]`'s 0.
