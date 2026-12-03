---
id: live-site-role
summary: Heimdall knows its role on a Slurm site: a login node sends runs and stack builds to Slurm by itself, --here keeps one there; a compute node never submits
affects: cluster, scale, stack
code: framework/runner/site.py
---

# Heimdall's role on a site (live)

## Now holds

- **The role** (`site.role()`): `$HEIMDALL_ROLE` when set (`workstation`, `login`, `compute`); else `compute` inside a Slurm job (`$SLURM_JOB_ID`, so an `srun` shell too, or Heimdall's own `$HEIMDALL_CLUSTER_JOB`); else `login` when Himinbjorg's `machine.toml` has a `[cluster]` table; else `workstation`. A machine becomes a site by that table alone, its keys being every work dir's `[cluster]` defaults as before.
- **On a login node, `heimdall run` submits its points as `heimdall cluster` does**, saying so on stderr. It stays on the node with `--here`, and for what only reads (`--plan`, `--why`, `--show-config`) or a later stage alone (`--stages plot`). An option `heimdall cluster` has no counterpart for (`--detach`, `--mark`, `--wait`, `--stages` with `run`, …) is refused there, with `--here` as the hint.
- **On a login node, `heimdall u-env stack build` and `bifrost -b`/`-c` submit the build as one Slurm job**: `<Himinbjorg>/forge/build-<stamp>.sbatch`, its log `forge/logs/build-<job>.log`, its keys machine.toml's `[cluster]` with `[cluster.build]` over them (`cpus` 8 unless given; a `time` required in one of them; `sbatch` lines such as `"--exclude=n76"`, and `setup` lines, as a work dir's jobs have them). `--here` builds on the node; `stack build`'s read-only options (`--list`, `--dry-run`, `--check-urls`, …) stay there. `bifrost` writes its choice into machine.toml before the job runs, and says so.
- **On a login node, `heimdall utils build` takes `[cluster] login_cores` (4)** unless `-j` is given, not every core.
- **A compute node never submits**: it runs what it is given.
- **The stack builder's Python** (`site.builder_python`, for `stack build` and a build job): `$HEIMDALL_PYTHON`, then `python3.14` … `python3.9`, then `python3` on PATH, the first of 3.9 or newer, never the base's or the venv's: a site's `/usr/bin/python3` of 3.6 is passed over.

## No longer holds

- On a login node a plain `heimdall run` no longer runs its points there, nor `utils build` with every core.
- `heimdall u-env stack build` no longer takes the first `python3` on PATH whatever its version.

## Decisions

- **V518** A machine is a Slurm site by machine.toml's `[cluster]`, and the role is read, never set: login there, compute in any Slurm job. Gave up: a role switch of its own, until a site needs one (`$HEIMDALL_ROLE`).
- **V519** On a login node heavy commands go to Slurm by themselves, `--here` keeping one: a note was easy to miss (`make -j 40` on hpc's). Gave up: running there unasked.

## Stable pages need

- setup/cluster.md: the role; a login node's run and build as jobs, `--here`; `[cluster.build]`, `login_cores`.
- design/decisions/cluster.md: V518, V519.
- reference (generated): `[cluster.build]`, `[cluster] login_cores`, `--here`.
