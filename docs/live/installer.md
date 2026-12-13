---
id: live-installer
summary: round 58: ./install.sh and recipes/install.py, one way in; the questions, the saved answers, the progress drawn
affects: stack, platforms, cluster, environment
issue: I-60, I-222
code: install.sh, recipes/install.py, recipes/machine_toml.py, recipes/progress.py, recipes/build_stack.py
---

# One installer (live)

## Now holds

- `./install.sh` (POSIX sh, at the repo's root) finds the Python as `recipes/bootstrap.sh` did (deleted, with
  `recipes/platforms/mac/build.sh`) (`$HEIMDALL_PYTHON`,
  `python3.14`…`python3.9`, `python3`, `--module`, else pixi's, fetched as `base.toml` pins it) and runs
  `recipes/install.py`; on macOS it first refuses a Rosetta shell and a Mac without Xcode's command-line tools.
  `--slurm --time T [--partition P] [--account A] [--cpus N] [--sbatch "WORDS"]` submits `install.py --yes` with the
  saved answers (`<Himinbjorg>/machine.toml`, or `--answers FILE`; none: refused, saying to answer first); `--sbatch`'s
  words go to `sbatch` (`--exclude=n76`, I-222). It exports `HEIMDALL_INSTALL_SH=1`, which `build_stack.py`'s macOS
  preflight asks for (`HEIMDALL_BUILD_SH` before).

- `recipes/install.py` asks, as the design's mock: 1/4 where (the parent of a folder always named `Himinbjorg`; a path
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

## Decisions

- The engine runs after the questions in the installer's place (`os.execv`), with the answers as its words.

## Stable pages need

- `setup/fresh-machine.md`, `setup/cluster.md`, `setup/platforms.md`, `setup/stack.md`: `./install.sh` the way in.
