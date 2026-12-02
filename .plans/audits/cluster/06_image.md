# 06 · The image: entry, execution, data, program, exit

Route B of the three (A native pixi, C a bootstrap then A, B the image). A and C need no coordination beyond a filesystem the login and compute nodes share (`param`'s Lustre; `hpc`'s home is to be seen from a node, A1). The image does: it is read-only, and Heimdall writes in several places that today all resolve inside it. Read from the code at `fed075e`.

## What Heimdall reads and writes, by owner

| Layer | What | Where today | In the image today |
|---|---|---|---|
| **Program** (one per build) | the checkout | `$HEIMDALL` | `/opt/heimdall`, read-only: right |
| | base, stack, venv, framework apps | `$HEIMDALL_MACHINE/{base,stack,apps}`, derived from `HEIMDALL_MACHINE` (`gjallarhorn.sh`: `HEIMDALL_INSTALL=$_heimdall_base/stack`) | `/opt/himinbjorg/…`, read-only: right |
| | shipped tools | `$HEIMDALL/framework/tools` | right |
| | LHAPDF sets | `$HEIMDALL_INSTALL/LHAPDF/share/LHAPDF` (`heimdall_env.sh:267`) | baked in; a set not baked cannot be added |
| **Machine state** (one per user and host) | the run registry | `<Himinbjorg>/runs` (`paths.py:420`; `$HEIMDALL_RUNS` overrides) | `/opt/himinbjorg/runs`: **read-only, wrong** |
| | known work dirs | `<Himinbjorg>/workdirs.toml` (`workdirs.py:37`; `$HEIMDALL_WORKDIRS` overrides) | **wrong** |
| | the machine's settings, `[cluster]` defaults | `<Himinbjorg>/machine.toml` (`paths.py:425`) | the image's own, not the host's: **wrong** |
| | the machine's tools, style | `<Himinbjorg>/tools`, `style.toml` (`paths.py:465`, `plot_style.py:398`) | **wrong** |
| | images | `<Himinbjorg>/images` (`image.py:43`) | host only: right |
| **User data** (per work dir) | configs, modules, datasets, records, results, cache, reports, tools | the work dir | bound at its own path: right |
| | compiled module programs, Rivet analyses | `<work>/build` (`paths.py:393`) | bound; built with the image's compilers |
| | data outside the work dir | a dataset linking elsewhere, an extra PDF set, an event file | **not bound**: unreachable |
| **Transient** | watch sockets, the live-runs folder | `$TMPDIR/heimdall-watch`, `$TMPDIR/heimdall-runs-<uid>` (`events.py:102`, `runs.py:299`) | Apptainer binds the host's `/tmp` (`mount tmp = yes` on `param`): right on one machine |

So the image needs one split that native use never needed: **program root ≠ state root.** `HEIMDALL_MACHINE` means both today.

## Points of entry

1. **A shell in the image:** `gjallarhorn --image NAME [title]` (`launch.sh --image`): exists.
2. **One command:** `launch.sh --image NAME heimdall …`: exists, but needs a Heimdall checkout on the host to find `launch.sh`.
3. **`heimdall` on a host with no Heimdall and no Python** (`param`): missing. A shim the image writes for itself (`apptainer run x.sif --install-shim ~/bin`): a `heimdall` script that runs `apptainer exec` with the binds and variables below, so every command reads as it does natively.
4. **A Slurm job:** the job script's `apptainer exec` (`cluster.py:122-131`): exists, with the gaps below.

## Execution

- **Binds,** one rule for all four entries: the work dir; the host's state root; `/tmp`; each path the work dir's datasets and settings name outside it (resolved, deduplicated), plus `[image] bind = [...]` for the rest. `--cleanenv`, with only Heimdall's variables passed.
- **Planning inside the image** (I-86): the plan hashes the image's binaries, so a job's re-plan agrees (closes C2).
- **Slurm from inside:** there is no `sbatch` in the image, and binding the host's Slurm in (its libraries, munge's socket, its config) breaks on a glibc that differs. So the image writes the submission (scripts and the `sbatch` lines, as `--plan` prints them), and the shim runs it on the host; `--status` and `--cancel` the same way (`squeue`, `sacct`, `scancel` on the host, their output handed back in). That is I-86's `submit.sh`.
- **User code:** module programs and Rivet analyses are compiled inside the image, by its compilers, into `<work>/build`. A work dir used both natively and from an image builds twice, or keeps two `build/`s (`build/<image revision>/`).
- **Extending:** `bifrost <pkg>` writes into the base, which is read-only. Either a new image (labels say what it holds), or an `--overlay` for trying a package out, never for a recorded run.

## Points of exit

- **Results never live in the image:** records, results, reports and plots are in the work dir on the host's filesystem; the registry in the host's state root. Nothing is copied out.
- **Provenance:** `image.inside()` records the image's path and labels (revision, packages, date). The labels are what a reader can trust: a `.sif` path can be replaced by another file. A record could carry the image's own hash (Apptainer's SIF descriptor, cheap) beside them.
- **Identities:** a point's identity hashes the image's `exe_sha256`, so one image gives one set of identities on every machine it runs on; the same work dir run natively gives others. A Run never mixes them: `--as-configured` refuses a changed point already (C2), and the native and image points simply do not pool in the library.
- **Logs:** a job's log in `records/…/cluster/<stamp>/logs/`, as natively.

## Questions for the design plan

- **QI1 · The split. Decided 2026-12-02 (the developer's naming):** `HEIMDALL` is where Heimdall is (the checkout); `HIMINBJORG` is Himinbjorg, replacing `HEIMDALL_MACHINE`; other variables only where the image needs them, keeping the image's own locations apart from the host's. The proposal that follows from it:

  | Variable | Native | In an image |
  |---|---|---|
  | `HEIMDALL` | the checkout (`~/Github/Heimdall`) | the image's checkout, `/opt/heimdall` |
  | `HIMINBJORG` | `~/Himinbjorg`: what this machine built, and its state | the host's Himinbjorg, bound in: **state only** (`runs/`, `workdirs.toml`, `machine.toml`, `tools/`, `style.toml`, `images/`, `forge/` as scratch) |
  | `HIMINBJORG_IMAGE` | unset | `/opt/himinbjorg`: the image's own base, stack, venv and apps |
  | `HEIMDALL_IMAGE` | unset | the `.sif` the process runs in (provenance, and a guard against an image launched inside an image); replaces reading `APPTAINER_CONTAINER` (`image.py:143`) |
  | `HEIMDALL_INSTALL`, `_APPS`, `_BASE`, `_VENV` | derived from `HIMINBJORG` (or `stacks/<toolkit>/`), as now | derived from `HIMINBJORG_IMAGE` |
  | `HEIMDALL_FORGE` | `HIMINBJORG/forge` | `HIMINBJORG/forge` too: scratch must be writable, and the image's forge is removed at build |

  The rule in one line: **the program comes from `HIMINBJORG_IMAGE` when it is set, else from `HIMINBJORG`; the state always from `HIMINBJORG`.** The rename: 93 lines in 40 files (`git grep HEIMDALL_MACHINE`, about half in tests); no shell rc names it on the lab PC. For one release `HEIMDALL_MACHINE` is read when `HIMINBJORG` is not set and said once as retired, as `heimdall_env.sh` did for the `HEP_` names: a detached worker started before the change still carries the old name.
- **QI2 · The host's entry.** (a) the shim the image installs; (b) a Heimdall checkout on the host too. **Recommend (a):** `param` has no Python to run a checkout.
- **QI3 · Slurm.** (a) the image writes the submission, the host's shim runs it; (b) the host's Slurm bound into the image. **Recommend (a).**
- **QI4 · Extending an image.** (a) a new image; (b) an overlay too, marked in provenance. **Recommend (a)**, (b) for trying a package only.
- **QI5 · Docker.** A Dockerfile from the same steps as `heimdall.def`, for Docker Desktop on macOS and Windows, which Apptainer converts to a `.sif`: one recipe. **Recommend: later,** after the `.sif` has run on `param`.
- **QI6 · PDF sets and other data outside.** (a) baked at build (`packages` and `pdf_sets` of the image's recipe) plus `LHAPDF_DATA_PATH` extended by a host folder bound in; (b) baked only. **Recommend (a).**

**Closed when:** from a host with no Heimdall checkout, the shim runs `heimdall run` of the Demo and `heimdall cluster` of it (emulated Slurm), every write lands on the host (work dir, state root), the image's tree is never written, and a job's re-plan agrees with the plan.
