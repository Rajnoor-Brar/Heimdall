---
id: live-image-route
summary: design 19 P3 as built: the program root apart from the state root, the shim (`--install-shim`), Slurm on the host by its relay
affects: cluster, environment, scale
code: framework/runner/paths.py, framework/runner/cluster.py, framework/runner/cluster_probe.py, gjallarhorn.sh, env/heimdall_env.sh, launch.sh, recipes/platforms/container/heimdall.def, recipes/platforms/container/shim.sh
issue: none
---

# The image route (live)

## Now holds

- **Two roots** (round 46 P12.2, design 19 P3 step 3). The program root is what runs: inside an image, its own Himinbjorg (`$HIMINBJORG_IMAGE`, `/opt/himinbjorg`, read-only, set by `heimdall.def`'s `%environment`), else Himinbjorg. The state root is what is kept, always `$HIMINBJORG`, the host's: `runs/`, `workdirs.toml`, `machine.toml`, `tools/`, `style.toml`, `images/`, `forge/`. `paths.program_root()` gives the first; `stack_dir`, `installs_dir`, `apps_dir` follow it; `forge_dir` inside an image is the state root's `forge/`. `gjallarhorn.sh` loads the stack, apps and base from the program root, and `HEIMDALL_FORGE` from the state root inside an image. `env/heimdall_env.sh` sources the program root's `machine.sh`, the image's own lines, not the host's. `launch.sh` looks for the stack in the program root. The image's `%environment` keeps a `$HIMINBJORG` passed in, else its own.
- **An identity reads the same in and out of an image.** The program root is one more form of `{machine}` in `paths.portable_texts`. Its stack and apps are `{stack}` and `{apps}` as anywhere. Image binaries are the image's own: `heimdall.def` builds its own stack, so a point made in an image pools only with points of the same image (see Stable pages need).
- **The shim** (P12.3, step 5). `apptainer run <image>.sif --install-shim <dir>` writes `<dir>/heimdall` from `recipes/platforms/container/shim.sh`, with the image's path in it (`launch.sh`, run as the image's `%runscript`, reads `$APPTAINER_CONTAINER`). Outside an image it is refused. `heimdall <command…>` runs `/opt/heimdall/launch.sh heimdall <command…>` in the image; `heimdall --raw <argv…>` runs any program there with the environment loaded. `$HEIMDALL_IMAGE` names another image. The runtime is `apptainer`, else `singularity`, else a module of either (`module load apptainer`, the module system's init sourced when `module` is not yet defined).
- **Binds, one rule** (step 4): the state root (made if missing), `$PWD`, the work dir (`$HEIMDALL_WORK`, else the nearest `heimdall.toml` upward), the relay's folder and each of `$HEIMDALL_BINDS` (colon-separated). A path is bound once, and only if it exists. `--cleanenv`: what goes in is `HIMINBJORG`, `HEIMDALL_IMAGE`, `HEIMDALL_SHIM`, `HEIMDALL_RELAY`, `HEIMDALL_WORK`, every other `HEIMDALL_*` but the program's (`HEIMDALL`, `_INSTALL`, `_APPS`, `_FORGE`, `_BASE`, `_VENV`, `_STACK`), every `SLURM_*`, `TERM`, `LANG`, `LC_*`, `USER`, `LOGNAME`, `TZ`, `COLUMNS`. They go as `APPTAINERENV_` and `SINGULARITYENV_` both. The terminal stays the command's; `USR1` (`stop_before`) and `TERM` are passed to it.
- **Slurm on the host, by a relay** (P12.4, step 6; I-86, C2). While its command runs, the shim serves a private folder (`mktemp -d $TMPDIR/heimdall-relay.*`, removed at the end). `paths.host_run(argv)` writes a request there (NUL-separated, renamed into place) and waits for the answer (`.rc`, `.out`, `.err`), up to 300 s. Without `$HEIMDALL_RELAY` it is `subprocess.run`. The relay runs `sbatch`, `squeue`, `sacct`, `scancel`, `sinfo`, `scontrol`, and `which` (`paths.host_which`); anything else gets 126 and `the relay runs Slurm's commands only`. Every Slurm call of `cluster.py`, `cluster_probe.py` and `house_status.py` goes by them. A Slurm call in `site.py` (the stack's build job, native only) does not.
- **A job in an image is the shim** (step 6). When this process runs in an image under a shim (`$HIMINBJORG_IMAGE` and `$HEIMDALL_SHIM`), a job script sources no loader. It exports `HEIMDALL_IMAGE` and execs the shim (`exec <shim> run …`), so each job runs the image its plan was made in. The probe's node side is `<shim> --raw env PYTHONPATH=/opt/heimdall/framework <python> -m runner.cluster_probe node …`. D9's refusal of `[slurm] image` stays for a native plan; its hint names the shim.

## Decisions

- **V583** Slurm stays on the host by a relay, not by design 19 P3's `submit.sh`. The shim serves a private folder through which the image asks for Slurm's six commands, and nothing else. It is one path for a submission's chain (each `sbatch` needs the last one's id), `spread`'s `sinfo`/`squeue`, `--status`, `--cancel`, `runs` and the probe, all as natively. Gave up: a `submit.sh` run after the image exits, which leaves the registry entry and `jobs.toml` without their ids and has no answer for the reads.

## Stable pages need

- `environment`, `layout`: `$HIMINBJORG_IMAGE`, the program root apart from the state root; `HEIMDALL_IMAGE`, `HEIMDALL_SHIM`, `HEIMDALL_RELAY`, `HEIMDALL_BINDS`.
- `setup/images`: the shim, its binds and its relay; `[slurm] image`'s refusal and the shim instead.
- `scale` § images, and design 19 P3's "the only stack whose binaries are the lab PC's own": the image builds its own stack in Ubuntu 24.04, so its binaries are not the lab PC's. Its points pool with each other (the same image on any machine), not with the lab PC's native ones.
