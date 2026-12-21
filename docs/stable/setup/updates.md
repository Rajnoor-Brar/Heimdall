---
id: updates
summary: keeping a cluster site current: Heimdall's code and Himinbjorg's stack (newer tools, new tools), on a native site and on an image site
code: launch.sh, recipes/platforms/container/shim.sh, recipes/engine/build_stack.py, framework/core/primitives/image.py, framework/utilities/fetched/fetched.py, framework/core/offices/site.py, recipes/engine/install.py, recipes/engine/images.py
---

# Keeping a site current

A site holds two things that change: **Heimdall**, the checkout that runs, and **Himinbjorg**, the stack it runs on (the base, the tools, the apps built against them). How each is updated depends on where the stack comes from: built on the site (native), or an Apptainer image (an image site, when the site's OS is too old for the build: [cluster](cluster.md)).

**On this page:** [Before any update](#before-any-update) · [Native site](#native-site) · [Image site](#image-site) · [After an update](#after-an-update)

| | Native site | Image site |
|---|---|---|
| Heimdall | `git pull --ff-only` in its checkout | `git pull --ff-only` in the checkout bound over the image |
| A newer or new tool | built on the site, as a Slurm job | a new image built on the lab PC, copied over |
| Where it is edited | the lab PC, pushed; never on the site | the same |

## Before any update

- **Not while a submission runs.** Its jobs run the site's Heimdall when they start, and its job scripts were written by the old one: a pending task, the finish job or the sync job would meet the new code. Wait until `heimdall runs` shows none pending.
- Commit and push on the lab PC first: a site's checkout is only ever pulled, never edited.

## Native site

**Heimdall.** In the site's checkout, `git pull --ff-only`. What the pull changed says what comes next:

- an app's sources (`framework/apps`, a work dir's `modules/`): `heimdall utils build` (`--framework` for Heimdall's apps). A rebuilt binary is in every identity that ran it, so its points run again.
- the recipes: `heimdall u-env stack status` says what is `changed`; build it as below.
- the venv's requirements: the import error names the package.

**Himinbjorg: a newer version, or a new tool.** A version, a flag or a package is a TOML edit in the recipes ([stack](stack.md)); a new tool also needs its tool folder ([tool-contract](../internals/tool-contract.md)). Commit, push, pull on the site, then build there:

- `heimdall u-env stack build packages=<the set>`, or `bifrost -b <tool>` (from its recipe) or `bifrost -c <tool>` (ready-made from conda-forge), or `bifrost <pkg>` for a base package ([environment](environment.md)).
- On a login node each build goes to Slurm as one job, its resources from `[slurm.build]` over `[slurm]` in the site's `machine.toml`; its log is under `<Himinbjorg>/forge/logs/`.
- Every new binary changes the identities of the points that use it: they run again.

The site's `machine.toml` is its own (its `[slurm]`, its `bifrost` packages): a pull never changes it.

## Image site

The image is read-only: its stack, its apps and its own copy of Heimdall (`/opt/heimdall`). The site's `heimdall` is the image's shim ([images](images.md)), installed with a checkout of Heimdall on the site bound over `/opt/heimdall`, and `gjallarhorn` in `~/.bashrc`:

```bash
module load apptainer        # where it is a module
apptainer exec --bind ~/Github/Heimdall:/opt/heimdall ~/images/<name>.sif \
    /opt/heimdall/launch.sh --install-shim ~/bin --dev ~/Github/Heimdall --shell
```

**Heimdall.** `git pull --ff-only` in that checkout: the next command and every job (they run the shim) use it, and a record names the checkout's revision. Then:

- if the shim itself changed (`recipes/platforms/container/shim.sh`), run the install line again: `~/bin/heimdall` is a copy.
- this holds while the image's compiled parts still match the code. `heimdall u-env where` names the image; its revision is `heimdall u-env image`'s label. When `git diff --stat <that revision> HEAD -- framework/apps modules env gjallarhorn.sh recipes` shows changes, the code may expect apps the image lacks: build a new image.

**Himinbjorg: a newer version, or a new tool.** `bifrost` and `stack build` are refused in an image. On the lab PC:

1. Edit the recipes (and the tool folder, for a new tool), and commit: a build refuses a checkout with uncommitted changes.
2. `heimdall u-env image build packages=<the set> --name <name>`: hours for a source-built set, about 25 GB free while building, and it downloads. `heimdall u-env image` lists the images and their labels (the old one's `heimdall.packages` is the set to start from).
3. Copy `<Himinbjorg>/images/<name>.sif` into the site's `~/images/` (several GB). Or, on the site, `./install.sh` in its checkout, mode `f`, with `<lab-pc>:<Himinbjorg>/images/<name>.sif` as the source: it copies the image into that Himinbjorg's `images/`, checks its architecture and writes its shim ([images](images.md)).
4. Try it per shell with `HEIMDALL_IMAGE=~/images/<name>.sif`; switch by running the install line above with the new image. Keep the old image until the new one is proven.

A new image changes the binaries, so its points run again; the work dir's compiled code is kept per image revision (`build-images/<revision>/`), so the old builds stay beside the new. The site's state (`machine.toml`, `runs/`, `workdirs.toml`) is the host's and outlives any image.

## After an update

- `heimdall u-env where`: which Heimdall, at which revision, over which image.
- `heimdall utils check` in the work dir: every configuration planned (slow on a large errand).
- `heimdall utils sites --probe`: a node against the login node.
- From the lab PC, `heimdall site do <site> -- u-env where` says the same at a distance.
