---
id: stack
summary: how build_stack.py builds the stack: settings and their layers, cores, resuming, downloads, adding a package, what each package is
code: recipes/engine/build_stack.py, recipes/engine/install.py, recipes/config/settings.toml, recipes/config/order.toml, recipes/config/platforms.toml, recipes/engine/machine.py
---

# Building the stack

`build_stack.py` builds the software Heimdall runs on, into Himinbjorg. The data says what is built; the engine knows five steps (fetch, unpack, configure or cmake, install, stamp) and five kinds of package: `autotools`, `cmake`, `unpack`, `none` and `external`. A version bump, flag or package is a TOML edit, never a code change. Every setting: [stack settings](../../reference/settings/stack.md).

**On this page:** [Settings and layers](#settings-and-layers) · [Resuming and rebuilding](#resuming-and-rebuilding) · [Downloads](#downloads) · [A new package](#a-new-package) · [The core packages](#the-core-packages)

| File | Is |
|---|---|
| `packages/<name>.toml` | one recipe a file, its patches in `packages/<name>/`: [recipe-format](recipe-format.md) |
| `order.toml` | the order the recipes are built in |
| `toolkits/` | one file per toolkit (`standard.toml` is @standard): [toolkits](toolkits.md) |
| `settings.toml` | the run's settings, each with its default |
| `base.toml` | the conda base: [base](base.md) |
| `platforms.toml` | what a platform changes besides its recipes' own `when` blocks: [platforms](platforms.md) |
| `install.py` | the installer `./install.sh` runs: the questions, the summary, the saved answers ([fresh-machine](fresh-machine.md)) |
| `verify.py` | a package's checks, after it installs and in `heimdall u-env stack doctor` |
| `machine.py` | `where`; `adopt` moves a stack built inside a checkout, by links and moves only |

`heimdall u-env stack build|list|status|doctor` wraps it (`build` through the installer, `recipes/engine/install.py`, as `./install.sh` runs it), with the first Python of 3.9 or newer on PATH, never the base's or the venv's. On a login node the build is one Slurm job, `--here` keeping it there ([cluster](cluster.md)). Sources and builds stay in `forge/`; `stack/` holds installs only.

## Settings and layers

`key=value` for any setting (`cores=8 graphics=OFF`), `<package>.<key>=value` for a package (`root.release=6.42.00`, `fastjet.patch=`), `key+=value` appends to a list, `env.VAR=…` and `<package>.env.VAR=…` set one variable. `--config my.toml` for many.

**The layers, lowest first:** the recipes (`packages/`, then Himinbjorg's `recipes.toml`) and `settings.toml`; the base's; the platform's (`platforms.toml`); the toolkits asked for, each after what it extends; `machine.toml`; `--config` files; the command line. `--list @<toolkit>` says which layer changed which value. Under every layer lie each recipe's release table and its own `when` blocks, read at the release the layers take; a recipe lists several releases, its default the proven one, and `machine.toml`'s `[packages.<name>] release` pins another ([recipe-format](recipe-format.md)).

**`machine.toml`,** written once from a template and yours to edit, is a layer of `[settings]`, `[env]` and `[packages.<name>]`. A list appends to the shipped one, unless its table says `replace = ["pdf_sets"]`; anything else replaces. `[slurm]` holds this machine's Slurm defaults and makes it a login node; `[sites.<site>]` the sites it runs on ([sites](../guide/sites.md)). `[watch] columns` (1 to 12, 5 by default) is how many names a row the views' grids of ended points show: the terminal's, so never a work dir's or an errand's. `[runs]` is how often a run's state files are written and when a silent job is lost, for this machine's filesystems ([run-tree](../internals/run-tree.md)).

```toml
[settings]
cores = 20
setup_extra = ["module load gcc/13"]

[packages.root]
args = ["-Dcuda=ON"]          # after ROOT's own arguments
```

**Cores.** `cores` is how many compilers run at once; `0` takes the CPUs idle when it starts, logical CPUs less the load average. `root_cores` is ROOT's and Rivet's, because each compiler takes memory: `0` gives one per 1.3 GB available, at most `cores`. At every core, Rivet's once took a 14 GB machine down.

**Choosing packages.** `packages = "core"`, `"all"`, a toolkit (`packages=@lab`), or names (`packages="rivet pythia8"`). What a named package needs is added; order is `order.toml`'s. `from=conda-forge` takes what conda-forge carries ready-made, with any set ([toolkits](toolkits.md)).

## Resuming and rebuilding

A finished package is stamped (`stack/.stamps/<name>-<release>`: its recipe's digest, then `minutes=<n>`, the build's time, the next estimate when the recipe has no `minutes`) and skipped, so the same command resumes after a failure, a reboot or Ctrl-C. A changed release builds.

A recipe changed otherwise is named, never rebuilt by itself: `--rebuild <package>` builds it, with every installed package needing it; `--rebuild-all` every package of `packages=…` (built here, not ready-made or external), or with no `packages=` every one installed or failed here and what needs them (`nothing is installed to rebuild` when none is). `--rebuild all` is refused: `all` names a group, not a package.

A `.building` marker means the attempt did not finish. A package installed another way, its probe file there, is used as it is.

Source is unpacked afresh each time, and a rebuild installs into an empty folder: the old install is moved to `<folder>.old` before the first package of that folder is configured and removed after the last is built (FastJet's folder is fjcontrib's too, ThePEG's Herwig's); one a failed try left is kept, as the older install. A shared folder one of whose packages the build leaves as it is, is installed over, said.

The C++ standard of a built stack cannot change in place: an isolated toolkit builds another.

**After an OS upgrade.** On the base, nothing but glibc comes from the OS. `heimdall u-env stack doctor` names what no longer resolves, and `--rebuild-broken` rebuilds exactly those and their dependents.

## Downloads

Every tarball is fetched first, four at a time, so a dead link stops the run in its first minute. A `url` may list mirrors; a download resumes and retries; a web page, cut-off file or wrong `sha256` is refused and named. `--check-urls` asks every URL first, `--sha256` prints checksums as recipe lines. A tarball already in `forge/downloads/<name>-<release>.<ext>` is used as it is, so a machine with no network can build from copied tarballs.

`--dry-run` prints the whole build as a bash script (`--resume`: only what the prefix lacks); `--platform mac --dry-run` another platform's. `--toolkits` lists the toolkits, `--base` makes the base only, `--update-base` brings its packages to their newest first.

On a terminal, each download draws a bar (bytes, rate, time left) and each package its stage, `k of n objects` while it compiles, the whole's bar weighted by minutes and its log's last three lines; each settles as one `✓` line, all a pipe or a log gets (`recipes/engine/progress.py`; `HEIMDALL_PLAIN` for plain).

Each package logs to `forge/logs/<name>.log`; a failure stops at once, prints its first error lines with a line of context and the log's last 15, and names the log.

## A new package

A `[packages.<name>]` table, best in Himinbjorg's `recipes.toml`, is a recipe for every toolkit; a shipped one is a file in `packages/` and a line of `order.toml`. Its keys, releases, `when` blocks and placeholders: [recipe-format](recipe-format.md).

## The core packages

`heimdall u-env stack list` shows each with its release, and `--list` what this run would build. `lhapdf` and `pdfsets` (PDFs: the sets of the setting `pdf_sets`, which holds those Heimdall's own checks and tests read; a machine adds its own in `machine.toml`, where the list appends); `hepmc3`, `hepmc2` (events); `fastjet`, `fjcontrib` (jets, patched for SISCone); `root` (App_yd2rt, Delphes, modules); `yoda`, `rivet`; `pythia8` (with ROOT's and Rivet's plugins, built after them); `thepeg`, `herwig`; `delphes`. Extra: `sherpa`, `madgraph`, `whizard`, `onnxruntime`, `geant4`, `hdf5`.

**Known caveats.** MadGraph and ONNX Runtime rename releases often: on a 404, set `madgraph.url`. Delphes 3.5.1 worked with ROOT 6.40 here, is untested with 6.42, and upstream has not released against either. Geant4's datasets need network during its build. CMSSW and Key4hep come from CVMFS in a container; never mix their environment with this stack's. Pip wheels of FastJet or HepMC3 do not match the stack's symbols: every compiled HEP library is built here.

Why recipes are as they are: [build-fixes](build-fixes.md).
