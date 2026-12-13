---
id: live-installer
summary: round 58: ./install.sh and recipes/install.py, one way in; the modes (native, an image built, an image taken), the questions, the saved answers, the progress drawn
affects: stack, platforms, cluster, environment, images, fresh-machine, layout, updates, decisions-stack
issue: I-60, I-222
code: install.sh, recipes/install.py, recipes/images.py, recipes/machine_toml.py, recipes/progress.py, recipes/build_stack.py, recipes/platforms/container/heimdall.def, framework/runner/image.py
---

# One installer (live)

## Now holds

- `./install.sh` (POSIX sh, at the repo's root) finds the Python as `recipes/bootstrap.sh` did (deleted, with
  `recipes/platforms/mac/build.sh`) (`$HEIMDALL_PYTHON`,
  `python3.14`…`python3.9`, `python3`, `--module`, else pixi's Python 3.12) and runs
  `recipes/install.py`; on macOS it first refuses a Rosetta shell and a Mac without Xcode's command-line tools.
  `--slurm --time T [--partition P] [--account A] [--cpus N] [--sbatch "WORDS"]` submits `install.py --yes` with the
  saved answers (`<Himinbjorg>/machine.toml`, or `--answers FILE`; none: refused, saying to answer first); `--sbatch`'s
  words go to `sbatch` (`--exclude=n76`, I-222). It exports `HEIMDALL_INSTALL_SH=1`, which `build_stack.py`'s macOS
  preflight asks for (`HEIMDALL_BUILD_SH` before).

- `recipes/install.py` asks first how it is installed: `n` native here (the default), `i` build an image, `f` from
  an image (`--mode native|image|from-image`; saved as `[install] mode`, written only when not native). On a Mac `i`
  and `f` are refused: an image runs on Linux of its own architecture.
- Native, it asks, as the design's mock: 1/4 where (the parent of a folder always named `Himinbjorg`; a path
  ending `Himinbjorg` is taken as the folder; a missing or unwritable parent asked again; the downloads' folder, the new
  setting `downloads`, "" for `<Himinbjorg>/forge/downloads`), 2/4 what (a toolkit, tools from the recipes' table, or
  both; a typo gets the near names; what they need is added and said; ready-made y/n; a release per package of the run,
  by `recipe.pick`'s rules), 3/4 how (`cores`, `root_cores`, `graphics`), then 4/4 the summary: each package, its
  release and status, source or conda-forge, what this host's `when` blocks set (`said["adds"]`), `(needed)`; size and
  time from a recipe's optional `gb` and `minutes` keys ("at least" while recipes lack them); warnings for new releases
  and too little free space. `b` builds, `d` prints the dry run, `s` saves only, `q` writes nothing.
- The answers go into `<Himinbjorg>/machine.toml` (from the template when missing; comments kept, by
  `recipes/machine_toml.py`, which bifrost's `set_list` and `set_key` now use): `[install] toolkit, tools, from`,
  `[settings] cores, root_cores, graphics` (and `downloads` when given), `[packages.<n>] release` for a release not
  the default. A rerun with `[install]` asks nothing (`--ask` asks again; `--answers FILE` reads another's); `--yes`
  builds without the choice. With no terminal, only `--yes` runs. `key=value` words go to the engine after the answers.
- `i`, an image: 1/4 what and 2/4 how as natively, 3/4 the image: its name (the toolkit's, else `heimdall`), then
  `f` just the file (any folder; nothing else is made, and with no Himinbjorg nothing is saved) or `u` used here too
  (Himinbjorg's `images/`, then its shim, as `f` below). `d` prints the filled `heimdall.def` and the build's command
  and builds nothing. `b` preflights, each refusal with what to do: the runtime; `build --fakeroot` of a
  `Bootstrap: scratch` definition (refused: `/etc/subuid` and `/etc/subgid`); 25 GB free under the image's folder and
  the temp folder; a clean checkout (`--dirty`). On a login node it asks before building there, naming
  `./install.sh --slurm`. The build (`recipes/images.py`, standard library, Python 3.9) copies the checkout's tracked
  files and the answers (native, no host's path) into a stage; `heimdall.def`'s `%post` runs
  `install.py --answers /opt/answers.toml --yes machine=/opt/himinbjorg shell_rc=false` and the line's `key=value`
  words, and writes the label `heimdall.arch` (`uname -m`, through `$APPTAINER_LABELS`); `heimdall.answers` is the
  answers' sha256, 12 characters. Its output goes to `<image>.log`; the stack's `==>` and `✓` lines settle on the board.
  Flags: `--name`, `--to FOLDER`, `--use-here`, `--dirty`.
- `heimdall u-env image build [key=value…] [--name N] [--dirty] [--here]` is `install.py --mode image --yes …`
  (`packages=@primary` unless given); on a login node it is the build job, its command that. `framework/runner/image.py`
  keeps the listing, the labels and `inside()`; rendering and building moved to `recipes/images.py`.
- `f`, from an image: 1/3 where, 2/3 the source (a `.sif` path, or `host:path`, copied by `rsync --partial --progress`,
  else `scp`, into a temp folder beside Himinbjorg; a registry is refused) and the shim's folder (`~/bin`) and whether
  gjallarhorn goes in the shell's rc (asked; a scripted call never writes it). Checked before anything is written: the
  runtime, and `heimdall.arch` equal to this machine's (an image without it is refused). Then copied into
  `<Himinbjorg>/images/`, and `<runtime> run <sif> --install-shim <folder> [--shell]`. Saved: `[install] mode, image,
  source, shim, rc`. A rerun checks the image is there and the shim names it; nothing is copied unless `--ask`.
  Scripted: `--mode from-image --image SOURCE [--shim DIR] --yes`.
- Downloads draw their progress (`recipes/progress.py`): on a terminal (stderr, `HEIMDALL_PLAIN` unset) a bar per
  live file (bytes of its total, rate, time left; no bar when the server gives no length) and the whole under them,
  redrawn in place; each finished file settles as `✓ <archive>  <size>  sha256 ok  <time>` (or `✗ … failed`), which is
  all a pipe or a log gets. `download()` counts a resumed `.part`'s bytes as had.
- The base's `pixi install` shows its phase from what it leaves, not from its output (it prints nearly nothing to a
  log): "solving" until `base/pixi.lock` is written, then "fetching and linking: k of n packages", k the base's
  `conda-meta/` records, n the lock's packages.
- A package's build draws, on a terminal: `<name>  <stage>` (unpack, `patch <file>` each, configure, compile,
  install, or the program a `pre`/`post` runs) with `k of n objects` (ninja's or make's `[k/n]`) or CMake's `p%` while
  it compiles; under it `[i/n]`, a bar over the whole weighted by each package's minutes, elapsed, time left (when
  every package has an estimate), its log's path; the log's last three lines under those. A finished package settles
  as `✓ <name> <release>  <time>  checks ok  patched: <files>`.
- A stamp is its digest, then `minutes=<n>` (that build's time): the next estimate when the recipe has no
  `minutes`. Only the first line is the digest.
- `heimdall u-env stack build` runs the installer (`--yes` when the line holds words, `packages=…` or settings), on
  every platform; its modes that build nothing (`--base`, `--verify`, `--check-urls`, `--sha256`, `--toolkits`,
  `--packages-sh`, `--list`) go to `build_stack.py`. A scripted call (`--yes packages=…`) needs no saved answers and
  writes none; `--dry-run` takes the saved answers and writes nothing. The login node's build job runs
  `install.py --yes`. `bifrost -b` still calls the engine.

- pixi's Python, when no Python on PATH will do (2026-12-13, the developer's order): Himinbjorg's own pixi
  (`<Himinbjorg>/forge/pixi/bin/`, `bootstrap-python`) when a build set it up; else a throwaway in `~/.pixi`
  (`bin/pixi`, `downloads/` with its archive, `cache/`, `bin/heimdall-python`, the mark `.heimdall-bootstrap`), fetched
  as `base.toml` pins it, before the questions say where Himinbjorg goes. A build (not a dry run) then sets pixi up in
  the Himinbjorg chosen (`install.settle`): the archive copied into its downloads, the program into `forge/pixi/`,
  `bootstrap-python` written, and the build runs on it; `~/.pixi` is removed when it holds the mark. Someone's own
  `~/.pixi` (no mark) is used as it is: only `bin/heimdall-python` is added, and removed by the build. A dry run, an
  image's build and a from-image install leave the throwaway.

## Decisions

- The engine runs after the questions in the installer's place (`os.execv`), with the answers as its words.
- An image's build lives in `recipes/` (`images.py`), not the framework: the installer runs on Python 3.9, before any
  stack, and `framework/runner/paths.py` needs 3.11's `tomllib`.
- The bootstrap's pixi is a throwaway in `~/.pixi`, set up in Himinbjorg by the build: the place is known only after
  the questions. This replaces V513 (stack decisions: the bootstrap in the build's own places), for the crystallise.

## Stable pages need

- Round 58 P6.2 wrote the round's (stack, platforms, base, toolkits, fresh-machine, environment, cluster, images,
  layout, build-fixes, build-fixes-generators, and the new recipe-format and build-fixes-mac).
- cluster and fresh-machine: pixi's Python is a throwaway in `~/.pixi` until the build sets pixi up in Himinbjorg
  (above); fresh-machine's `curl` is needed only to fetch it, and `wget` does too.
- design/decisions/stack: V513 replaced (above).
