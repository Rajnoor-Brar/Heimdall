---
id: example-image
summary: an Apptainer image of Heimdall and its stack, start to end: making it, running in it here, putting it on a cluster with its shim, driving that site, updating it
code: framework/core/primitives/image.py, launch.sh, recipes/platforms/container/shim.sh
---

# Making an image, and running a site from it

You build Heimdall and its whole stack into one Apptainer image on your workstation, check it there, then run it on a cluster whose OS is too old to build the stack. This page strings the steps together; each links the page that owns its details. Building an image downloads gigabytes and takes hours from source, so this walk-through was not run end to end for this page.

**On this page:** [What an image is](#what-an-image-is) · [Making it](#making-it) · [Using it here](#using-it-here) · [Putting it on a cluster](#putting-it-on-a-cluster) · [Driving the site from here](#driving-the-site-from-here) · [Updating](#updating) · [Limits](#limits)

## What an image is

- **One read-only file**, `<Himinbjorg>/images/<name>.sif`, holding a clean copy of this Heimdall (`/opt/heimdall`) and a Himinbjorg built inside it (`/opt/himinbjorg`).
- **Work dirs stay outside**, bound at their own paths, so paths in provenance mean the same in and out of the image.
- **Two roots:** what runs is the image's; what is kept (`machine.toml`, `runs/`, `workdirs.toml`, `tools/`, `forge/`) is the host's.
- **Its own points.** The image builds its own binaries, so its points pool with the same image's on any machine, never with a native stack's.

Why an image and not a native build: [cluster](../setup/cluster.md). Every detail: [images](../setup/images.md).

## Making it

Needs `apptainer` (else `singularity`), your user in `/etc/subuid` and `/etc/subgid` to build without sudo, about 25 GB free while building, and 3 GB of memory per ROOT or Rivet compiler.

```bash
heimdall u-env image build packages=core from=conda-forge root_cores=2 --name core   # minutes: ready-made packages
heimdall u-env image build packages=@primary --name primary                         # hours: the full toolkit from source
heimdall u-env image                                                                # every image and its labels
```

Or `./install.sh` and choose mode `i`, which asks what goes in, as for a native install. Any `key=value` goes to the build as `heimdall u-env stack build` takes it ([settings-stack](../../reference/settings/stack.md)); toolkits: [toolkits](../setup/toolkits.md).

The build takes the committed checkout; `--dirty` takes uncommitted changes as they are. Downloads already in Himinbjorg's `forge/downloads` are reused. On a Slurm login node the build is one Slurm job (`--here` builds on the node).

## Using it here

```bash
gjallarhorn --image core jets                      # a shell in the image, in the work dir titled jets
launch.sh --image core heimdall run Demo/mpi       # one command in it
launch.sh --image core --dev …                     # this checkout bound over the image's Heimdall: your code, its stack
```

Check it before you take it anywhere:

```bash
launch.sh --image core heimdall u-env where --heimdall    # prints /opt/heimdall
cd ~/studies/jets && launch.sh --image core heimdall utils check   # exits 0
```

A work dir's module programs and Rivet plugins built inside the image go to `build-images/<revision>/`, seen there as `build/`, so they never mix with native builds.

## Putting it on a cluster

On the cluster, with a checkout of Heimdall in `~/Github/Heimdall`:

```bash
./install.sh                                       # mode f: from an image; the source is <workstation>:<Himinbjorg>/images/core.sif
```

This copies the image into that machine's Himinbjorg `images/`, checks its architecture, and writes its shim. By hand instead:

```bash
module load apptainer                              # where it is a module
apptainer exec --bind ~/Github/Heimdall:/opt/heimdall ~/images/core.sif \
    /opt/heimdall/launch.sh --install-shim ~/bin --dev ~/Github/Heimdall --shell
```

`~/bin/heimdall` is now the **shim**: every `heimdall …` runs in the image, with your checkout bound over its Heimdall (`--dev`), and `--shell` adds `gjallarhorn` to your shell's rc file. Slurm's commands reach the host through the shim's relay, and each job runs the image its plan was made in.

From here on, the cluster is driven as in [slurm](slurm.md): `machine.toml`'s `[slurm]`, `heimdall utils sites --probe`, then `heimdall run … --with slurm`. Plan inside the image: a native plan naming `[slurm] image` is refused.

## Driving the site from here

```toml
# the workstation's machine.toml
[sites.hpc]
ssh      = ["hpc"]
with     = "slurm"
route    = "image"                     # the site runs Heimdall through its shim
heimdall = "~/bin/heimdall"            # with route = "image": the shim
```

```bash
heimdall site send hpc                 # send the work dir's configs, modules and tools
heimdall site do hpc -- run Demo/big --with slurm     # submit there
heimdall retrieve hpc Demo/big         # bring the Run home
```

The twin and fetching: [sites](../guide/sites.md). Every `[sites.<site>]` key: [files](../../reference/files.md).

## Updating

| What changed | Do |
|---|---|
| Heimdall's Python code | `git pull --ff-only` in the site's checkout; the next command and job use it |
| the shim itself | run the install line again: `~/bin/heimdall` is a copy |
| apps, modules, recipes (`git diff --stat <image revision> HEAD -- framework/apps modules env gjallarhorn.sh recipes` shows changes) | a new image |
| a newer or a new tool | a new image, built on the workstation and copied over |

Try a new image per shell first, `HEIMDALL_IMAGE=~/images/new.sif heimdall …`, and keep the old one until the new one is proven. A new image changes the binaries, so its points run again. More: [updates](../setup/updates.md).

## Limits

- An image runs on Linux of its own architecture. A Mac installs natively.
- It is read-only: `bifrost` and `heimdall u-env stack build` are refused inside it.
- The host's environment never reaches it (`--cleanenv`), except `HIMINBJORG`, `HEIMDALL_*`, `SLURM_*`, the terminal's and the locale's. `$HEIMDALL_BINDS` (colon-separated) binds more folders.
- Keep images private: copy them as files, never push them to a registry.
