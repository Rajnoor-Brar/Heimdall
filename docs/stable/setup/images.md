---
id: images
summary: Heimdall and Himinbjorg as one Apptainer image: building, using, its shim on a site, the binds and the relay, a checkout over it, what it can and cannot do
code: recipes/engine/images.py, recipes/engine/install.py, framework/core/primitives/image.py, framework/core/primitives/paths.py, recipes/platforms/container/heimdall.def, recipes/platforms/container/shim.sh, launch.sh
---

# Apptainer images

An image holds a clean copy of this Heimdall and Himinbjorg built inside it (`/opt/heimdall`, `/opt/himinbjorg`), read-only, in Himinbjorg's `images/`. Work dirs stay outside, bound at their own paths, so paths in provenance mean the same on both sides. No Docker.

**Needs:** the system's `apptainer`, else `singularity` (setuid or user namespaces, so never in Himinbjorg). To build without sudo, the user in `/etc/subuid` and `/etc/subgid`. About 3 GB for `packages=core from=conda-forge`, 10 GB for `@primary`, 25 GB free while building, and 3 GB of memory per ROOT or Rivet compiler. It downloads Ubuntu and the stack, and takes minutes with a ready-made set, hours from source.

```bash
./install.sh                                    # mode i: build an image (the file alone, or used here too)
./install.sh                                    # mode f: from an image, a .sif here or host:path
heimdall u-env image build packages=core from=conda-forge root_cores=2 --name core   # → images/core.sif, nothing asked
heimdall u-env image                                                         # the images and their labels
gjallarhorn --image core <title>                                 # a shell in it, in that work dir
launch.sh --image core heimdall run Jets/jets                    # one command
launch.sh --image core --dev …                                   # binds this checkout over the image's Heimdall
```

- The installer asks what goes in as for a native install, then preflights: the runtime, `build --fakeroot`, the free space, a clean checkout (`--dirty` takes uncommitted changes). Each refusal says what to do. Inside, the installer runs again on the answers given, nothing asked. On a Slurm login node `heimdall u-env image build` is one Slurm job (`--here` builds on the node).
- The build binds Himinbjorg's `forge/downloads`, so a tarball or package already fetched is not fetched again, and a new one joins the host's cache. Any `key=value` goes to the build as `heimdall u-env stack build` takes it.
- Labels say Heimdall's revision, the packages, the date, the architecture (`heimdall.arch`) and the answers' digest (`heimdall.answers`). An image runs on Linux of its own architecture: taking one checks `heimdall.arch` before anything is written, and a Mac installs natively.
- From an image (mode `f`): copied into Himinbjorg's `images/` (`host:path` by `rsync`, else `scp`; never a registry), then its shim written (below). A rerun checks the image and its shim, and copies nothing.
- The host's environment never reaches it (`--cleanenv`).
- A point run inside records the image and its revision in provenance; the identity is the tools' binaries', as always. The image builds its own stack, so its points pool with the same image's on any machine, never with a native stack's.
- **It is read-only.** Runs write only the work dir. A change of Heimdall is a new image, or `--dev`.
- Keep images private: move them as files, never push to a registry.
- On a site whose stack is an image, its Heimdall is a checkout bound over the image's, and a new tool is a new image: [updates](updates.md).

## On a site: the shim

```bash
apptainer run core.sif --install-shim ~/bin [--dev CHECKOUT] [--shell]
```

writes `~/bin/heimdall`, which runs each command in the image: `heimdall <command…>` reads as a native one, `heimdall --raw <argv…>` runs any program there with the environment loaded, `$HEIMDALL_IMAGE` names another image. The runtime is `apptainer`, else `singularity`, else a module of either. `--shell` writes the rc block, so `gjallarhorn [<title>]` opens a shell in the image, in that work dir.

- **Two roots.** What runs is the image's Himinbjorg (`$HIMINBJORG_IMAGE`, `/opt/himinbjorg`); what is kept is the host's `$HIMINBJORG`: `runs/`, `workdirs.toml`, `machine.toml`, `tools/`, `forge/`. An identity reads the same in and out of the image.
- **Binds:** the host's Himinbjorg, `$PWD`, the work dir (`$HEIMDALL_WORK`, else the nearest `heimdall.toml` upward), the relay's folder and each of `$HEIMDALL_BINDS` (colon-separated), each once and only if it exists. The work dir's `build-images/<revision>/` is seen as its `build/`, so module programs and Rivet plugins built in the image stay apart from the native ones.
- **The environment:** `--cleanenv`, passing `HIMINBJORG`, the `HEIMDALL_*` that are not the program's, every `SLURM_*`, and the terminal's and locale's. `USR1` (`stop_before`) and `TERM` reach the command.
- **Slurm by a relay.** While its command runs, the shim serves a private folder through which the image's Heimdall runs `sbatch`, `squeue`, `sacct`, `scancel`, `sinfo` and `scontrol` on the host, and nothing else. A launch from the image writes scripts that start the overseer and each foreman by the shim, so all run in the image it was planned in. `[slurm] image` on a native plan is refused: plan in the image instead.
- **An image older than Heimdall's PyPI packages** takes them from `<Himinbjorg>/venv-image`: run `heimdall --raw bash /opt/heimdall/env/overhaul.sh` once, through the shim.
- **PDF sets:** the image's own, then the host's `<Himinbjorg>/pdfsets` (added with `lhapdf --pdfdir <Himinbjorg>/pdfsets install <set>`).
- **`--dev CHECKOUT`** (or `$HEIMDALL_DEV`) binds a checkout over `/opt/heimdall` in every command and job: its code on the image's stack and apps, updated by `git pull`. Its revision, read on the host, is the one records name.

Checks: `launch.sh --image <name> heimdall u-env where --heimdall` prints `/opt/heimdall`; `launch.sh --image <name> heimdall utils check` exits 0 in a work dir. A real image has not been built and run end to end everywhere: treat a failure as a finding.
