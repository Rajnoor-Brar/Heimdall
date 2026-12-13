---
id: live-recipes
summary: round 58: one recipe system and one installer; what the recipes, the engine and the installer now hold
affects: stack, base, build-fixes, platforms, toolkits, environment
issue: I-80, I-60, I-61
code: install.sh, recipes/install.py, recipes/machine_toml.py, recipes/build_stack.py, recipes/recipe.py, recipes/platforms.toml, recipes/madgraph.py, recipes/settings.toml, gjallarhorn.sh, framework/runner/bifrost.py
---

# One recipe system, one installer (live)

## Now holds

- `pdf_sets` is the developer's sets (2026-12-11) and the sets Heimdall reads itself: `CT14lo` (Pythia8's and
  pdfsets' checks), `CT10` and `cteq6l1` (Whizard's configure), `CT14nlo`, `CT18NLO`, `PDF4LHC21_40` (tests, fixtures).
  `tests/runner/test_recipes_load.py` holds the second part.
- A recipe's `exports = { VAR = "…" }` (placeholders filled) is written, when the package is built, into
  `stack/.stamps/exports` (`<package> <VAR> <value>`, a rebuild replacing its own lines); `env/heimdall_env.sh`
  exports each after its own defaults. Not in the digest.
- LHAPDF is built with `--datadir={install}/data`: its own data folder, where `lhapdf install` puts the sets, is
  `stack/LHAPDF/data/LHAPDF`, and its `exports` sets `LHAPDF_DATA_PATH` there. A stack whose LHAPDF was built before
  keeps `share/LHAPDF` (no exports line) until it is rebuilt.

- A recipe may list releases: `default = "<v>"` and `[releases."<v>"]` tables (`sha256`, `status` = `proven`, `new`
  or `broken`, `why`, any recipe key). A layer's `release` (machine.toml, `--config`, `<name>.release=` on the command
  line) wins over `default`; a prefix (`root.release=6.42`) takes the newest listed release it starts. An unlisted
  release is refused naming the nearest listed one; `--try` builds it on that one's table, as `new`. A `broken` release
  is refused without `--try`. A recipe with `release` and no `releases` works as before. `--list @<toolkit>` shows the
  release, its status, and the others listed.
- A recipe may hold `[[when]]` blocks (in a layer, `[[packages.<name>.when]]`): conditions `os` (`linux`, `mac`),
  `arch` (`x86_64`, `arm64`; `aarch64` is `arm64`), `release` and `compiler` (`"gcc >=13"`) as version specs, and `has`
  (`"root >=6.30"`). A block whose conditions all hold is laid over the recipe as a layer is, in order, after its
  release's table. A recipe's own blocks lie under every layer, read at the release the layers take
  (`root.extra+=…` on the command line comes after root's `os = "mac"` block); a block a layer adds is laid after
  the layers. A `has` block sets only `args`/`extra` and becomes an `optional` entry. Any other key in a block is
  refused. `--platform mac` and `--arch arm64` set the host for a dry run anywhere.
- `patches = [...]`: after `patch`, in order; a bare file name is the recipe's own (`recipes/packages/<name>/`), a path
  with a folder is from the repo's root. A missing or failing patch stops the build naming it, the release and the
  layers that set it. A single patch hashes as `recipes/patches/<file>` wherever it is, so moving it rebuilds nothing.
- A recipe's digest holds the helper scripts its commands run (`{repo}/recipes/<x>.py|sh`) and the files each names
  under `recipes/packages/`: `hdf5`, `madanalysis5` and `madgraph` show `changed` once (I-61).
- `{cc}`, `{cxx}`, `{fc}`: the base's compilers, read from its conda activation (`etc/conda/activate.d/`), else
  `cc`, `c++`, `gfortran`.
- MadGraph's offline HEPToolsInstallers are patched by `recipes/packages/madgraph/heptools-installers.patch`
  (`madgraph.py loop-tools`, `patch -p0` in `HEPTools/`), in place of a text rewrite that stopped on the `._*.sh`
  files MadGraph 3.8.1's tarball holds.

- The recipes are `recipes/packages/<name>.toml`, one file each, built in `recipes/order.toml`'s order (a file not
  named there, or a name without a file, is refused). `recipes/toolkits/standard.toml` is the toolkit @standard only
  (`description`, `[standard]`). A machine's `recipes.toml` and a toolkit's `[packages.<name>]` change them as before.

- Each recipe defaults to the release the lab PC built (proven), the newer listed as `new`: ROOT 6.40.04 (6.42.00),
  FastJet 3.5.0 (3.5.3), fjcontrib 1.104 (1.105), HDF5 2.2.0 (2.3.0), YODA 2.1.4 (2.1.5), Rivet 4.1.4 (4.1.5),
  MadAnalysis 5 1.11.1 (1.11.3), Whizard 3.1.8 (3.2.0), ONNX Runtime 1.29.0 (1.32.0), Geant4 11.4.2 (11.4.3). A machine
  takes the newer with `<name>.release = "…"` in its machine.toml. A release's table lies under every layer.

- The Mac's fixes are the recipes' own `[[when]] os = "mac"` blocks, each with its `why`. Each Mac patch applies to
  every cached release it is chosen for (`patch --dry-run`); where a release's code differs, the patch is remade for it
  under a `release` condition: ROOT's `<cstdlib>` fix is `root-6.42.00-mac-cstdlib.patch` from 6.42 (with
  ProgramStack.cpp) and `root-6.40.04-mac-cstdlib.patch` before it; `root-mac-llvm-headers.patch` on every release. `recipes/platforms.toml` holds what is not a recipe's: `[mac.settings]` (`graphics`,
  `setup_extra`) and, under `compiler = "clang >=23"`, libc++ 23's `_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23` in the
  build's `CPPFLAGS` and `CXXFLAGS`; it is laid after the base's layer, before the toolkits. On the Mac, FC and
  MadGraph's compilers are `{fc}` and `{cxx}`, the base's names. The base's per-recipe lines (the `--with-zlib={base}`
  family, ROOT's xrootd `pre`, the libtool `sed`, Whizard's `GPROF`) are each recipe's own, unconditional: the lab
  PC's digests do not move.

- `./install.sh` (POSIX sh, at the repo's root) finds the Python as `recipes/bootstrap.sh` did (`$HEIMDALL_PYTHON`,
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

### The recipe format (until `setup/recipe-format.md`)

```text
A recipe, `recipes/packages/<name>.toml` (its keys at the top level; `[[verify]]` tables after them), or a
layer's `[packages.<name>]`:
  release   its version: the stamp's, {release} below, and {series} (it without its last ".x")
  url       its tarball, or a list of mirrors tried in order (a web page or a cut-off file is refused)
  sha256    the tarball's checksum, checked when given (`build_stack.py --sha256` prints the archives')
  kind      autotools  ./configure --prefix={install} ARGS, make, make install, in {src}
            cmake      {src} built in {build} and installed into {install} (Release, C++{cxx_std})
            unpack     the tarball unpacked into {install}; nothing built
            none       only its pre and post commands
            external   never built here: `how` says where it comes from
  needs     the packages it builds against: added to a run when they are not installed
  group     "core" or "extra" ("all" is both); without one, a package joins a build only by name
  install   its directory under stack/ (default: its name); env/packages.sh lists them for the shell
  probe     the file that shows it installed (default: {install})
  args      configure or cmake arguments
  extra     more of them, after args: for a toolkit or the command line (root.extra="-Droofit=OFF"),
            without repeating args (CMake and configure take the last of a repeated option)
  optional  { "package [version spec]" = [args] }: added when that package is installed or in the run, at
            a version meeting the spec (">=6.30,<7", "6.40.*"; none: any): its release, or the base's
            installed version when it is ready-made
  patch     a patch (-p0) for the unpacked source; a path from Heimdall's root
  strip     the folder levels a tarball's paths carry before the source (default 1)
  env       environment for its commands
  pre, post commands run before configuring and after installing (in {src}; shell words, no shell)
  cores     how many compilers it runs at once, its make -j (default {cores})
  status    "new": a recipe no build has proven yet
  verify    [[packages.<name>.verify]]: what it must be able to do, checked after it installs and by
            `heimdall stack doctor` (recipes/verify.py says how)
  base      the conda-forge packages it needs in the base besides recipes/base.toml's
  conda     its conda-forge package, when it is taken ready-made ("fastjet-cxx"; a version spec may follow),
            or a list: the package, then specs that pin its build ("root_base * cxx{cxx_std}*")
  conda_std the C++ standards conda-forge builds it for, when only some: taken ready-made, it sets the
            stack's (cxx_std; the first, unless a layer set one of them)
  from      "source" (the default: built here), or "conda-forge": installed ready-made into the base
            instead (base = "conda" only; the @…-conda toolkits). What it needs must then be ready-made
            too, or there would be two of it: conda-forge's and the stack's.

Placeholders: any setting ({cores}, {graphics}, …), and {prefix} (Himinbjorg) {inst} {venv} {src} {build}
{install} {release} {series} {py} {pyxy} {pyinc} {cxxflags} {cflags} {ldflags} {arch} {machine} {dylib}
{repo}; {base}, the base's prefix (base = "conda"; {venv} is the same there); {dir_<package>}, where a
package is installed: stack/<its install>, or the base when it is ready-made ({dir_lhapdf}); {bin_<package>},
its programs' folder; {version_<package>}, its version (as optional's specs read it); and any
environment variable ({HOME}). A word that is only a list setting ({pdf_sets}) becomes its
words.
```

## No longer holds

- `base = "system"` (apt's `apt_packages`, or Homebrew's Brewfile, and a venv): retired (I-80). build_stack.py,
  gjallarhorn.sh and bifrost refuse it, and a Himinbjorg with a `venv/` and no `base/`, naming
  `python3 recipes/build_stack.py --base`. Gone with it: the settings `apt_packages`, `system` and `python`, a
  recipe's `apt` key, `recipes/platforms/mac/system.toml`, `Brewfile` and its README; `build.sh` is the conda path
  only. `HEIMDALL_VENV` is still set: the base's environment.

- `recipes/platforms/mac/mac.toml` and `conda.toml` (the platform's per-recipe layer), and `recipes/base.toml`'s
  `[packages.*]`: folded into the recipes (above). `base.toml` keeps `[pixi]`, `[base]` and `[env]`.

- The lab PC's earlier sets that nothing in the repo reads (`CT18NNLO`, the `MSTW2008lo*_nf*` family,
  `nNNPDF30_nlo_as_0118_A208_Z82`) are not installed by default; a machine adds them in `machine.toml`'s `pdf_sets`.

## Decisions

- Every TOML under `recipes/` must load (`test_recipes_load.py`).

## Stable pages need

- `setup/stack.md`: the PDF sets' rule.
- `setup/build-fixes-generators.md` (or the Mac's): MadGraph's installers patched by a patch file.
- `setup/platforms.md`, `setup/base.md`, `setup/stack.md`: the system base and Homebrew path are gone.
- `setup/build-fixes-mac.md`: the Mac's fixes are recipe `when` blocks and `platforms.toml` (its code line names the deleted files' successors).
