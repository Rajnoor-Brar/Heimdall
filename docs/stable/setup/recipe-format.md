---
id: recipe-format
summary: a recipe's keys, its releases and when blocks, the placeholders; where recipes live and how a machine adds its own
code: recipes/packages, recipes/config/order.toml, recipes/engine/recipe.py, recipes/engine/build_stack.py, recipes/config/platforms.toml
---

# The recipe format

A recipe says how one package is fetched and built. Read this before adding a recipe, changing one, or writing a machine's own. Why a recipe is written as it is: [build-fixes](build-fixes.md), [build-fixes-generators](build-fixes-generators.md), [build-fixes-mac](build-fixes-mac.md).

**On this page:** [Where recipes are](#where-recipes-are) · [A machine's own recipes](#a-machines-own-recipes) · [The keys](#the-keys) · [Several releases](#several-releases) · [When blocks](#when-blocks) · [Placeholders](#placeholders) · [What rebuilds a package](#what-rebuilds-a-package)

## Where recipes are

- `recipes/packages/<name>/recipe.toml`: one recipe a file, its keys at the top level, `[[verify]]` tables after them. Files a recipe uses (its patches) sit in `recipes/packages/<name>/`.
- `recipes/config/order.toml`: the order they are built in. A file not named there, or a name without a file, is refused.
- A layer changes a recipe with a `[packages.<name>]` table: a toolkit (`recipes/toolkits/`, or Himinbjorg's `toolkits/`), Himinbjorg's `recipes.toml` and `machine.toml`, a `--config` file, the command line (`root.extra+=-Droofit=OFF`). The layers and their order: [stack](stack.md). A list a layer gives appends to the one below it, unless the table names it in `replace = ["key"]`; anything else replaces.
- `recipes/config/platforms.toml`: what a platform changes that is no recipe's (its settings, the build's environment, under `[[<platform>.when]]` conditions).

## A machine's own recipes

Himinbjorg's `recipes.toml` holds `[packages.<name>]` tables laid right after the shipped recipes: a recipe there is as one of them. A toolkit may name it, `bifrost -b <name>` builds it, `bifrost -c <name>` takes it from conda-forge when it names a `conda` package, and `python3 recipes/engine/build_stack.py --list` shows it. A table with a shipped recipe's name changes that recipe for every toolkit. This machine's changes to a shipped recipe belong in `machine.toml`'s `[packages.<name>]`, laid last.

```toml
[packages.mytool]
release  = "1.2"
url      = "https://example.org/mytool-{release}.tar.gz"
kind     = "cmake"
needs    = ["root", "hepmc3"]
args     = ["-DROOT_DIR={dir_root}/cmake", "-DHEPMC3_DIR={dir_hepmc3}"]
optional = { "root >=6.30" = ["-DWITH_RNTUPLE=ON"] }
conda    = "mytool"                # its conda-forge package, when there is one
```

## The keys

| Key | What it says |
|---|---|
| `release` | its version: the stamp's, `{release}`, and `{series}` (it without its last `.x`) |
| `url` | its tarball, or a list of mirrors tried in order (a web page or a cut-off file is refused) |
| `sha256` | the tarball's checksum, checked when given (`build_stack.py --sha256` prints the archives') |
| `kind` | `autotools` (`./configure --prefix={install}`, `make`, `make install`, in `{src}`); `cmake` (`{src}` built in `{build}`, installed into `{install}`, Release, `C++{cxx_std}`); `unpack` (the tarball unpacked into `{install}`); `none` (its `pre` and `post` only); `external` (never built here: `how` says where it comes from) |
| `needs` | the packages it builds against: added to a run when not installed |
| `group` | `core` or `extra`; without one, a package joins a build only by name |
| `install` | its folder under `stack/` (default its name); `env/packages.sh` lists them for the shell |
| `probe` | the file that shows it installed (default `{install}`) |
| `args` | configure or cmake arguments |
| `extra` | more, after `args`: for a layer, without repeating `args` (CMake and configure take the last of a repeated option) |
| `optional` | `{ "package [spec]" = [args] }`: added when that package is installed or in the run at a version meeting the spec (`">=6.30,<7"`, `"6.40.*"`; none: any) |
| `patch` | one patch (`-p0`) for the unpacked source, a path from Heimdall's root |
| `patches` | patches applied after `patch`, in order: a bare file name is the recipe's own (`recipes/packages/<name>/`), a path with a folder is from the repo's root. A missing or failing one stops the build, naming it, the release and the layers that set it |
| `strip` | the folder levels a tarball's paths carry before the source (default 1) |
| `env` | environment for its commands |
| `pre`, `post` | commands run before configuring and after installing (in `{src}`; shell words, no shell) |
| `cores` | its `make -j` (default `{cores}`) |
| `status` | `proven`, `new` (no build has proven it) or `broken` |
| `exports` | `{ VAR = "…" }`: written when it is built into `stack/.stamps/exports`; the shell exports each |
| `gb`, `minutes` | its size installed and its build's time at full cores: the installer's summary sums them. Without `minutes`, the last build's time (the stamp's) is the estimate |
| `verify` | `[[verify]]` tables: what it must be able to do, checked after it installs and by `heimdall u-env stack doctor` (`recipes/engine/verify.py`) |
| `base` | the conda-forge packages it needs in the base besides `recipes/config/base.toml`'s |
| `conda` | its conda-forge package when taken ready-made (`"fastjet-cxx"`, a spec may follow), or a list: the package, then specs pinning its build (`"root_base * cxx{cxx_std}*"`) |
| `conda_std` | the C++ standards conda-forge builds it for, when only some: taken ready-made, it sets the stack's `cxx_std` |
| `from` | `source` (built here) or `conda-forge` (installed ready-made into the base). The setting `from = "conda-forge"` gives it to every recipe with `conda` that no layer gave its own. What it needs must then be ready-made too |

## Several releases

A recipe may list releases: `default = "<v>"` and a `[releases."<v>"]` table each, holding `sha256`, `status`, `why` and any recipe key. The default is the release builds have proven; a newer one is `new` until a build proves it.

- A layer's `release` wins over `default`: `root.release = "6.42.00"` in `machine.toml` pins this machine's. A prefix (`root.release=6.42`) takes the newest listed release it starts.
- An unlisted release is refused, naming the nearest listed one; `--try` builds it on that one's table, as `new`. A `broken` release is refused without `--try`.
- `--list @<toolkit>` shows each package's release, its status and the others listed.

## When blocks

`[[when]]` blocks (in a layer, `[[packages.<name>.when]]`) change a recipe on some hosts or releases. A block holds conditions, a one-line `why`, and recipe keys laid over the recipe as a layer's are.

| Condition | Holds when |
|---|---|
| `os` | the host is `linux` or `mac` |
| `arch` | the host is `x86_64` or `arm64` (`aarch64` is `arm64`) |
| `release` | the recipe's release meets the spec (`">=6.42"`) |
| `compiler` | the base's compiler meets it (`"gcc >=13"`, `"clang >=23"`) |
| `has` | that package is in the run at a version meeting the spec (`"root >=6.30"`) |

A recipe's own blocks are read at the release the layers take and lie under every layer, so the command line still wins. A block a layer adds is laid after the layers. A `has` block sets only `args` or `extra`; it becomes an `optional` entry. `--platform mac` and `--arch arm64` set the host for a dry run on any machine.

## Placeholders

In any string: a setting (`{cores}`, `{graphics}`); `{prefix}` (Himinbjorg), `{src}`, `{build}`, `{install}`, `{release}`, `{series}`, `{py}`, `{pyxy}`, `{pyinc}`, `{cxxflags}`, `{cflags}`, `{ldflags}`, `{arch}`, `{machine}`, `{dylib}`, `{repo}`; `{base}` and `{venv}`, the base's prefix; `{cc}`, `{cxx}`, `{fc}`, the base's compilers (from its conda activation; else `cc`, `c++`, `gfortran`); `{dir_<package>}`, where a package is (`stack/<its install>`, or the base when ready-made); `{bin_<package>}`, its programs' folder; `{version_<package>}`, its version; any environment variable (`{HOME}`). A word that is only a list setting (`{pdf_sets}`) becomes its words.

## What rebuilds a package

Its stamp holds a digest of what its build depends on: `release`, `kind`, `args`, `extra`, `optional`, `patch`, `strip`, `env`, `pre`, `post`, `install`, the C++ standard and the optimisation flags, the base's when it compiles against it, its patches, the helper scripts its commands run (`{repo}/recipes/<x>.py`) and the files each names under `recipes/packages/`. The words are hashed before the placeholders are filled. A patch hashes by its file name, so moving it rebuilds nothing. Everything else (`url`, `sha256`, `status`, `why`, `gb`, `minutes`, `exports`, `verify`) can change without a rebuild.
