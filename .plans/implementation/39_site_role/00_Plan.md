# Round 39 · Heimdall knows its site's role (design 19, ahead of its P2)

Stage: implementation round, ordered by the developer 2026-12-03 ("write implementation plan and implement right away").
Source: round 38's P6 on `hpc` (a plain `utils build` ran `make -j 40` on the login node; nothing marks a machine a
cluster) and audit A5. Decisions, the developer taking the recommendations of 2026-12-03:

| id | decision |
|---|---|
| D1 | In design 19's area, under the name `[cluster]` (design 19's D11 renames it `[slurm]` later, with the rest). |
| D2 | On a login node heavy commands go to Slurm by themselves; `--here` runs one on the node. |
| D3 | Compute is any `SLURM_JOB_ID` (an `srun` shell too) or Heimdall's own `HEIMDALL_CLUSTER_JOB`. |
| D4 | A build is one Slurm job, `bootstrap.sh --slurm`'s script in Python with the machine's `[cluster]`. |

## The role

`site.role()`: `$HEIMDALL_ROLE` when set (`workstation`, `login`, `compute`); else `compute` in a Slurm job; else
`login` when Himinbjorg's `machine.toml` has `[cluster]`; else `workstation`. A login node is assumed until a job.

## Phases

| Phase | What | Verified when |
|---|---|---|
| P1 | `site.py`: the role; `[cluster.build]` (`time`, `cpus` 8, …) and `[cluster] login_cores` (4) in the schema; the build job's script and its submission | `tests/runner/test_site.py` |
| P2 | `heimdall run` on a login node submits as `heimdall cluster` (said); `--here` runs here; run-only options refused with the hint | `tests/runner/test_site.py -k run` |
| P3 | `heimdall u-env stack build` and `bifrost -b`/`-c` on a login node submit the build job; `--here`; `utils build` takes `login_cores` | `tests/runner/test_site.py -k build` |
| P4 | docs: a live page; the generated references | `tests/runner/test_docs.py` |
| P5 | on `hpc`: rsync Heimdall, `[cluster]` in `machine.toml`, Sherpa from `@primary` built as a job | the job's checks pass; `heimdall u-env stack status` shows sherpa |

Light commands (`--plan`, `status`, probes, `stack list`, `--dry-run`) stay local on every role; a compute node
never submits.

## Progress

- P1–P4 done in `82bdf42`: `tests/runner/test_site.py` 10 passed; the fast suite 3997 passed, 7 failed, 3 skipped (8:21):
  `test_encoding` was this round's (`builder_python`'s subprocess named no encoding), fixed before the commit; the 6
  palette tests fail at HEAD without this round (round 38's Implementation_Issues). `test_cluster_emulated.py` passed.
  The lab PC's role read: `workstation` (its machine.toml has no `[cluster]`).
- P5 done on `hpc` (2026-12-03): Heimdall rsynced at `751b3ec`; machine.toml (the bootstrap's template, every key a
  comment; backed up as `machine.toml.bak-20261203`) given `[cluster]` account `gen`, partition `day`,
  `sbatch = ["--exclude=n76"]` and `[cluster.build]` time `23:00:00`, cpus 8. `site.role()` read `login`.
  `bifrost -b@primary sherpa` on the login node wrote `forge/build-<stamp>.sbatch` and submitted job 176228
  (8 CPUs, no `--mem`); it ran on n122 in 23 min 21 s: `sherpa 3.0.5: check version: ok`, `check HepMC3, Rivet and
  LHAPDF interfaces: ok`. `heimdall u-env stack status` shows `sherpa 3.0.5 built`. Found: bifrost said
  "machine.toml holds the choice now" with no choice written (sherpa is built anyway); fixed in `466d228`.
