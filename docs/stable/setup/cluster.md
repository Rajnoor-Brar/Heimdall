---
id: cluster
summary: Heimdall on a Slurm cluster without sudo: an image or a user-space build, a machine's role, the bootstrap, where a site's lines go, the probe, filesystems, what has been proven
code: framework/core/execution/sizing.py, framework/core/execution/slurm.py, framework/core/offices/probe.py, framework/utilities/fetched/fetched.py, framework/core/offices/site.py, framework/core/primitives/image.py, install.sh
---

# On a cluster

**On this page:** [A machine's role](#a-machines-role) · [Building the stack (Way B)](#building-the-stack-way-b) · [The submission's rules](#the-submissions-rules) · [The probe](#the-probe) · [Filesystems and nodes](#filesystems-and-nodes) · [Proven so far](#proven-so-far)

| Way | When | How |
|---|---|---|
| **A. An image** | Apptainer or Singularity is installed | build elsewhere, copy the `.sif` over, install its shim ([images](images.md)) |
| B. A user-space build | no Apptainer | the conda base brings compilers and libraries with no sudo: `git`, a Python ≥ 3.9 for the builder, glibc ≥ 2.28; `graphics=OFF`; `geant4_data=OFF` with no network on the build node |

Running a configuration as Slurm jobs: [slurm](../guide/slurm.md). Running from another machine: [sites](../guide/sites.md).

## A machine's role

`$HEIMDALL_ROLE` (`workstation`, `login`, `compute`) when set; else `compute` inside a Slurm job (an `srun` shell too); else `login` when Himinbjorg's `machine.toml` has a `[slurm]` table, whose keys are every work dir's `[slurm]` defaults; else `workstation`.

- **A login node submits.** `heimdall run` goes to Slurm, saying so ([which way a run goes](../guide/slurm.md)); `--here` keeps it on the node. `heimdall u-env stack build` and `bifrost -b`/`-c` submit the build as one job (`<Himinbjorg>/forge/build-<stamp>.sbatch`, its log in `forge/logs/`), from `[slurm]` with `[slurm.build]` over it, a `time` required in one of them; `--here` builds on the node, and the read-only options (`--list`, `--dry-run`, `--check-urls`) stay there. `heimdall utils build` takes `[slurm] login_cores` unless `-j` is given.
- **A compute node never submits:** it runs what it is given.

## Building the stack (Way B)

`./install.sh` finds a Python of 3.9 or newer for the installer (`$HEIMDALL_PYTHON`, then `python3.14` … `python3.9` and `python3` on PATH; with `--module NAME`, that module loaded; else pixi's, fetched as `recipes/config/base.toml` pins it: Himinbjorg's own pixi when a build set it up, else a throwaway in `~/.pixi`, marked `.heimdall-bootstrap`, which the build moves into the Himinbjorg chosen and removes; someone's own `~/.pixi` is used, only `bin/heimdall-python` added and then removed), says which it took and why each before failed, then runs the installer. A site's `/usr/bin/python3` of 3.6 is passed over. Build arguments follow, after `--` when one could be read as the script's.

`./install.sh --slurm --time T [--partition P] [--account A] [--cpus N] [--sbatch "WORDS"]` builds in a job instead, with the saved answers, and prints its id and log. In a job, the build's `cores = 0` is the job's CPUs.

**Where a site's line goes:** a line every shell needs, the login shell included, or a module Heimdall's own build needs, goes in the stack's `setup_extra` (written to `<Himinbjorg>/machine.sh`, sourced in every shell and job); a line only a job needs before Heimdall loads, or a module the nodes lack, goes in `[slurm] setup`.

## The submission's rules

The plan is made on the login node, and its Run's `config/` is written before any `sbatch`; each job runs the Run as configured (`--as-configured`), so an edit to the config after it reaches no job.

- **Refused at `--plan` as at a submission:** `threads = 0`, which would be the login node's core count in every identity; `[slurm] image` on a native plan, whose identities hash this machine's binaries (plan in the image's own shell: [images](images.md)).
- **The guard fails closed.** A second submission while the Run's last one has jobs pending or running is refused; so is a failing or missing `squeue`. `--force` skips the guard, says so, and records `forced = true`. `jobs.toml` is written before the first `sbatch` (`state = "submitting"`), with each job id as it comes, and ends `submitted`, or `failed` with the ids it had: a process that dies mid-chain leaves a record the guard reads.
- **`run --here` beside a live submission** on a login node is refused, as the jobs' locks and the node's do not meet; `--here --force` runs it anyway. A look is not checked.
- **The CPUs each job asks** are printed with how they were reached: `points: 4 CPUs ([slurm] cpus)`, or with none set, the busiest point's busiest group, each table's term (`rivet ⌈1 × 1 × 1 (one) × 0.5⌉ = 1`). A tool's `cores = 0` counts no core; a point counts at least 1.
- **Another batch system** (HTCondor, PBS): not yet. Run `heimdall run` inside one allocation with a fixed `threads` and the allocation's CPUs to match. Never `threads=$SLURM_CPUS_PER_TASK`: `threads` is in each point's identity, so allocations of different sizes would never reuse a point.

## The probe

`heimdall utils sites --probe [--probe-wait MIN]` compares a node with the login node; `heimdall utils sites <site> --probe` runs it in that site's twin. On a site with no stack yet: `python -m runner.cluster_probe probe [--wait MIN] [WORK]`, with `PYTHONPATH` at Heimdall's `framework/`. It reads `[slurm]` from `machine.toml` and the work dir's `heimdall.toml` alone, its time its own five minutes whatever `[slurm] time` says, writes `<work>/.cache/probe/<stamp>/`, and submits one job: the `[slurm] setup` lines, then the node's side by the same Python, no `gjallarhorn.sh`. A job pending past the wait is cancelled with its reason; Ctrl-C cancels it.

Its rows, `check | login | node | verdict` (`same`, `differs`, `differs, by design`, `fails`):

- the paths of Heimdall, Himinbjorg and the work dir, which a node must see the same; Python and glibc;
- each of the work dir's, Himinbjorg's and `$TMPDIR`'s filesystem type and free space; a fifo made in the probe's folder; a token the login side wrote, read back;
- the sha256 of `heimdall` and of each compiled app (what the identities hash);
- conda-forge and PyPI reached within 5 s (the build's network on a node);
- the lock: `held` (the login side's `flock` seen on the node), `not held` (locks are that node's only, and the points library's pooling is unsafe there), or `unproven` (the login node serves the work dir's filesystem, and a server's own `flock` never meets its clients');
- the host and CPUs, which differ by design; the clock, node against login.

It exits 1 when a row fails, naming the job's log.

## Filesystems and nodes

- **`records/`**, with `.complete` markers and logs, stays on the shared filesystem: the finish job reads it. FIFOs and the `flock` of the prepare caches, the points library and a Run's drawing work on NFSv4 and Lustre mounted with `flock`; with `localflock` or old NFS a lock holds on one node only, and a pooling configuration's submission says so once. One refusing `mkfifo` fails the point at its start: use files for that chain.
- **The nodes run the login node's binaries:** same OS and architecture.
- **`$HEIMDALL` shared by several users:** read-only for them, each with their own work dirs.
- **A detached `heimdall run`** is refused in a Slurm job.
- **Keeping it current:** [updates](updates.md).

## Proven so far

On one real Slurm site, 2026-12: the stack built in Slurm jobs, as `./install.sh --slurm` now submits them (ROOT in about 3 h on 8 CPUs), each failure fixed and resubmitted; the apps built on the login node with `-j 4`; the Demo's 4 points of 1,000,000 events submitted, each about 3 min on a node, the finish (combine, post, plots, statistics) under 2 min; a second submission refused by the guard. The probe there: paths, Python, glibc, the apps' hashes and the network the same; the work dir's filesystem local on the login node and NFS on the nodes, so the lock `unproven`; the clock within seconds.

What it taught: a node can lack DNS, and the probe sees one node only (exclude such a node with `sbatch = ["--exclude=…"]`); a node's clock can run a minute ahead; with no `pdflatex` on the nodes the finish job makes `summary.html` and no `summary.pdf`. That run was a job a point: the workers, the mix and `spread` came after it, and are tested against an emulated Slurm. Way B has run on no second site: expect a failure per missing library.
