---
id: decisions-stack
summary: why the stack is built as it is: recipes, toolkits, the conda base, Himinbjorg, images, the cluster
---

# Decisions: the stack

The full account of each is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

- **V78** One registry of the software stack, `env/stack.toml`: each library's flags and version.
- **V107** `heimdall utils setup` makes a work dir from a template: a template edit, never a code change.
- **V109** The stack's recipes live in `recipes/`. Location now per V122.
- **V110** Toolkits: preset sets of tools for a kind of work, and your own.
- **V113** Portable where it was Linux-only: the watch socket, Paint's `base.toml`.
- **V114** `heimdall cluster`: a run as Slurm jobs, with no executor of its own, since a job is an ordinary `heimdall run`.
- **V116** Downloads are verified: mirrors, resuming, retries, checksums.
- **V117** A clean build environment, a preflight, explicit optional dependencies.
- **V118** Platform fixes as recipe lines; stamps that know their recipe.
- **V119** `heimdall doctor`: what a machine can do, checked by each recipe's `verify`. (Now `heimdall u-env stack doctor`: V416.)
- **V120** A support matrix: each machine's row from `doctor --record`.
- **V121** After an OS upgrade: what broke, and its rebuild, from recorded links.
- **V123** Toolkits as files, one package registry in `standard.toml`.
- **V124** The shell: bash only, one stack at a time, and a quit that undoes everything.
- **V135** The first run: one path per platform, from the clone to a drawn page.
- **V139** What porting a real study found: `setup` in a repository whose `.gitignore` ignores a work dir's file.
- **V140** A conda base is the default for a new Himinbjorg: no root needed.
- **V141** Ready-made toolkits from conda-forge.
- **V142** The program is `heimdall`; the loader is `gjallarhorn.sh`.
- **V143** `heimdall utils recognise`, `workdirs.toml`, `gjallarhorn [title]`.
- **V144** `bifrost`: adding packages to the environment.
- **V145** The machine's own recipes; flags gated by version.
- **V147** `bifrost -c` and `-b`: a tool ready-made or built, and what a switch costs.
- **V150** Apptainer images: the runtime is the system's, never Himinbjorg's.
- **V155** MadGraph pointed at the whole stack.
- **V189** NLO in Sherpa: one-loop providers, `@loops`, Amegic's compile in the prepare step.
- **V192** A build's compilers follow what the machine has free.
- **V193** Every recipe built here carries its archive's sha256.
- **V194** Small defects: a doubly defined constant, a dead branch.
- **V440** The CI workflow is retired with its Dockerfile, not run once: a core build takes hours of a hosted runner, nothing started it in a month, and it called `heimdall doctor`, gone since `stack doctor`.
- **V446** The dev tools live in `~/Himinbjorg/devtools/`, apart from the base: a base rebuilt or relocked never carries them, and they never move a package the stack was built against.
- **V513** The bootstrap's pixi is a throwaway in `~/.pixi`, marked, which the build sets up in the Himinbjorg chosen and removes: the place is known only after the questions. Gave up: the build's own places first (round 58's); a second pin.
- **V517** In a Slurm job the build's idle CPUs are the job's affinity, at most `$SLURM_CPUS_PER_TASK`, with no load subtracted: the load average is the node's, and other users' jobs made it 1 of 8. Outside Slurm V192 holds.
- **V613** One installer: `./install.sh` finds a Python and runs `recipes/engine/install.py`, which asks, saves the answers into `machine.toml`, then becomes the engine (`os.execv`) with the answers as its words. Gave up: a bootstrap and a build script a platform.
- **V614** An image's build lives in `recipes/engine/images.py`, not the framework: the installer runs on Python 3.9, before any stack, and the framework needs 3.11's `tomllib`.
- **V623** The recipes are a folder each, their patches beside them; the scripts a recipe runs stay where they were, since a package's digest hashes their paths.
- **V624**, **V719** Heimdall's own Python packages are PyPI wheels at tested versions: conda-forge's would have moved 45 of the base's. Where a base may not change, a venv of the same list serves.
