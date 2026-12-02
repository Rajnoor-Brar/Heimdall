# P3 · The image, and `param`

`param` (CentOS 7, glibc 2.17, no Python, setuid Apptainer, Lustre with `flock`) runs Heimdall: natively if the conda base solves with a 2.17 floor, else through an image built on the lab PC. The image is built either way: it is the only stack whose binaries are the lab PC's own, so its points pool across machines. Audit items: F1, F3, C2, D1, 06 (QI1–QI6), I-85, I-86.

## Context

- The base's sysroot follows pixi's default floor, glibc 2.28 (`recipes/base.toml:66-68`); Heimdall writes no `system-requirements` (F1). conda-forge builds for 2.17 exist; whether the whole set solves is untested.
- The image: `recipes/platforms/container/heimdall.def` (Ubuntu 24.04; `/opt/heimdall` a copied tree, no git; `/opt/himinbjorg`), `image.py` (`inside()` reads `APPTAINER_CONTAINER`, `image.py:143`), `launch.sh --image`, the job's `apptainer exec` (`cluster.py:122-131`).
- `HEIMDALL_MACHINE` means both the program's root and the state's (06); `git grep HEIMDALL_MACHINE`: 93 lines in 40 files.
- `param`'s Spack gives Python 3.11 (`module load spack`, then `source /home/apps/spack/share/spack/setup-env.sh`, then `spack load python@3.11`): a bootstrap helper only (D5).

## The work, in order

1. **The 2.17 floor, tried first** (gate 2 item 4b): `base_glibc` (default the host's `ldd --version`) written into the base's manifest as `system-requirements`; a pixi solve on `param`'s login node, nothing installed. If it solves: `param` is a route-A site through P1's bootstrap (Spack's Python as the helper), and the image's urgency drops to I-85's.
2. **The rename** (D6): `HIMINBJORG` everywhere `HEIMDALL_MACHINE` is; for one release `HEIMDALL_MACHINE` read when `HIMINBJORG` is unset, said once as retired (as `heimdall_env.sh` did for the `HEP_` names).
3. **Program root and state root apart** (QI1's rule): the program from `HIMINBJORG_IMAGE` when set, else `HIMINBJORG`; the state (`runs/`, `workdirs.toml`, `machine.toml`, `tools/`, `style.toml`, `images/`, `forge/`) always from `HIMINBJORG`. `HEIMDALL_IMAGE` names the `.sif` (provenance, and a guard against an image in an image).
4. **Binds, one rule for every entry:** the work dir; the host's `HIMINBJORG`; `/tmp`; each path the work dir's datasets and settings name outside it; `[image] bind`. `--cleanenv`, only Heimdall's variables passed.
5. **The shim** (D16, QI2): `apptainer run x.sif --install-shim ~/bin` writes `~/bin/heimdall`, which runs `apptainer exec` with step 4's binds; every command reads as natively.
6. **Planning inside, Slurm outside** (I-86, QI3): the image plans and writes the submission (`submit.sh`: the scripts and `sbatch` lines); the shim runs it on the host; `squeue`, `sacct`, `scancel` likewise on the host, their output handed in. Closes C2; D9's refusal lifted for an image.
7. **User code:** module programs and Rivet analyses compiled by the image's compilers into `<work>/build/<image revision>/`, apart from a native `build/`.
8. **PDF sets** (QI6): baked by the image recipe's `pdf_sets`, plus `LHAPDF_DATA_PATH` extended by a host folder bound in.
9. **F3:** a record made inside the image names the image's revision (its labels) where `git_state` returns `{}` (`record.py:453-465`).
10. **The image built** on the lab PC (gate 2 item 4c), copied to `param`, its `--probe` run there.

## Checks

- Tests: the state/program rule (a fake image root, read-only, and a writable state root in `forge/scratch/`: every write lands in the state root); the alias of `HEIMDALL_MACHINE`; the shim's command line; `submit.sh` from inside run by an emulated `sbatch` on the host (the existing emulation's real types).
- On `param`: the probe; the Demo by the shim, `--with slurm`; a job's re-plan agrees with the plan (no `changed`).

## Milestone

The Demo on `param`, through the shim or natively (step 1's answer). **Pause here.**

## Not yet specified

- Whether `param`'s nodes see `/home` with `flock` as the login node does (its probe).
- Apptainer 1.2.5 setuid with `--cleanenv` and binds on Lustre: unproven until step 10.
