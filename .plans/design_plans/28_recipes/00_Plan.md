# 28 One recipe system, one installer

Stage 2, design plan, for the developer. **Status:** approved 2026-12-12 (the developer's order "make implementation plan 58"); round [58](../../implementation/58_recipes/00_Plan.md) written.

**Source:** the developer's request of 2026-12-12: "a unified recipe system, with a common script to initiate the build, able to take OS/arch-specific actions, patches, args; the initiating script interactive: locations and options, a list of tools to pick from and the closest recipe; an options TOML (if this tool exists, put these args); streamline the recipes and remove the clutter." Read with `.plans/fixes/build_mac.md` (the first Mac build on the conda base, 14 fixes), and issues I-25, I-59, I-61, I-80, I-82, I-209.

## Context, read from the code

### What exists

| Piece | Is | Lines |
|---|---|---|
| `recipes/build_stack.py` | the engine: layers, toolkits, base, fetch, build, stamp, `--list`, `--dry-run` | 1829 |
| `recipes/toolkits/standard.toml` | all 56 recipes, in build order, its header the format's only spec | 937 |
| `recipes/toolkits/*.toml` | 22 more toolkits: sets of recipes plus changes; 4 of them (`*-conda`) only "the same, ready-made" | 4–71 each |
| `recipes/base.toml` | the conda base: pixi pin, conda packages per need and per platform, and a layer (`[settings] [env] [packages]`) under every build on it | 149 |
| `recipes/settings.toml` | every setting's default, `apt_packages` | 82 |
| `recipes/platforms/mac/` | `mac.toml` (layer), `conda.toml` / `system.toml` (layer per base), `Brewfile`, `build.sh`, `launch.sh`, README | ~330 |
| `recipes/platforms/container/` | `heimdall.def`, `shim.sh` (the image host) | 167 |
| `recipes/bootstrap.sh` | finds a Python ≥ 3.9 (or fetches pixi's), runs `build_stack.py`, here or as one Slurm job | 185 |
| `recipes/patches/` | 11 patches, flat | |
| `recipes/madgraph.py`, `madanalysis5.py`, `helpers/`, `pth.py`, `verify.py`, `machine.py` | helpers a recipe's commands call; the checks; `where`/`adopt` | |
| `recipes/build_by_hand.txt`, `devtools.txt`, `support/`, `*.template.toml` | a paste guide; dev venv pins; one doctor row; machine.toml's and recipes.toml's first text | |

Entry points today: `python3 recipes/build_stack.py`, `sh recipes/bootstrap.sh`, `bash recipes/platforms/mac/build.sh`, `heimdall u-env stack build` (`framework/runner/cli.py:381`, which picks `build.sh` on a Mac), `bifrost -b|-c` (`framework/runner/bifrost.py:284`). Five ways in, two of them (`bootstrap.sh`, `build.sh`) re-implementing "find a Python, fetch pixi from base.toml's pin" in shell, `build.sh` also re-deciding the base with `sed` on machine.toml (`build.sh:39-48`).

The layer order (`build_stack.py:433-487`): standard.toml, recipes.toml, settings.toml → base.toml's layer → `platforms/<p>/<p>.toml`, then `platforms/<p>/<base>.toml` → toolkits → machine.toml → `--config` → command line. A list appends unless `replace = [...]`; anything else replaces.

"If this tool exists, put these args" already exists: a recipe's `optional = { "root >=6.30" = [...] }` (`build_stack.py:1248`). It is per recipe only, and keys on packages only (not OS, arch, base).

### What the Mac build showed (`.plans/fixes/build_mac.md`, checked against the code)

Patching is done four ways, and only one is in the recipe's digest (`build_stack.py:767-781`):

1. `patch = "<file>"`: a scalar, so a second layer's replaces the first's. Hashed.
2. `pre = ["patch -p0 -i {repo}/…"]` (FastJet's iterator fix on the Mac, because standard.toml's SISCone `patch` would be overwritten): the command string is hashed, the patch file's content is not.
3. `pre = ["sed -i …"]` (base.toml's ROOT, ThePEG, Herwig): hashed as text, fine.
4. Python rewriting a vendored tarball's files at build time (`madgraph.py:_patch_heptools_installers`): not hashed at all (I-61).

OS/arch-specific values are written as literals: `arm64-apple-darwin20.0.0-gfortran` and `-clang++` in `platforms/mac/conda.toml`, although the base's activation exports `FC` and `CXX`.

### Broken at HEAD (found while planning)

- `recipes/toolkits/standard.toml:435`: `release` twice in `[packages.onnxruntime]`; `tomllib` refuses the file: no build, no `test_stack_build` runs.
- `recipes/settings.toml` `pdf_sets` (commit `b5d8c250`): drops `CT14lo` (read by Pythia8's and pdfsets' checks, `standard.toml:226,785`, the Demo fixtures, `run.toml`), `CT10` and `cteq6l1` (Whizard's configure turns LHAPDF off without them, `standard.toml:421`).
- `standard.toml` `[packages.lhapdf] args` (same commit): `--datadir`, `--with-pdfsets-path`, for every platform: LHAPDF's digest moves on the lab PC, so LHAPDF, Pythia8 and App_Pythia rebuild (ask-first).

### Claims corrected

- `docs/stable/setup/platforms.md` and `base.toml:96` say the Mac's conda base is unproven; the fixes file records it built through ROOT, LHAPDF, YODA, MadAnalysis 5, QCDLoop (MadGraph, Whizard, Rivet not yet confirmed).
- The reasons for the Mac fixes live in TOML comments and in `.plans/fixes/`; `docs/stable/setup/build-fixes.md` is meant to own them.

## The design (recommended)

### 1. A recipe is one file, and holds every platform's difference

`recipes/packages/<name>.toml` (56 files), its patches beside it in `recipes/packages/<name>/`. standard.toml's header becomes `docs/stable/setup/recipe-format.md`, the one spec. A recipe may hold **`[[when]]` blocks**: a condition and the keys it changes, laid in file order over the recipe as a layer is now (lists append, else replace):

```toml
# recipes/packages/root.toml
default = "6.40.04"                                        # what a build takes unless asked for another
url     = "https://root.cern/download/root_v{release}.source.tar.gz"
kind    = "cmake"
group   = "core"
args    = ["-Dmathmore=ON", "…"]

[releases."6.40.04"]                                       # one table per release it knows
sha256  = "…"
status  = "proven"                                         # built and checked: the lab PC, 2026-10

[releases."6.42.00"]
sha256  = "…"
status  = "new"                                            # offered, never the default until proven
args    = ["-Dbuiltin_civetweb=ON", "-Dbuiltin_vdt=ON"]   # what only this release needs

[[when]]
os      = "mac"
patches = ["mac-llvm-headers.patch"]                       # packages/root/: CrashRecoveryContext.cpp, rmain.cxx
args    = ["-Dcocoa=ON", "-Druntime_cxxmodules=OFF"]
why     = "libc++ 23 drops transitive includes; std -> Darwin module cycle (build-fixes-mac)"

[[when]]
os      = "mac"
release = ">=6.42"                                         # ProgramStack.cpp exists from 6.42 only
patches = ["mac-llvm-programstack.patch"]
```

Conditions: `os` (`linux`, `mac`), `arch` (`x86_64`, `arm64`), `release` (a version spec on this recipe's own release), `has` (another package and a version spec, as `optional`'s keys), `compiler` (`gcc`, `clang`, with a version spec). Several in one block are all required. `optional` becomes `[[when]] has`. `platforms/mac/*.toml` and base.toml's `[packages.*]` tables dissolve into the recipes they change; base.toml keeps only the base (pixi, conda packages, `[env]`).

### 1a. Several releases, one default

A recipe lists the releases it knows in `[releases."<v>"]` (its `sha256`, `status`, and any key only that release needs, laid over the recipe like a `when` block) and names its `default`. A build takes the default; `root=6.42.00` on the command line, `[packages.root] release = "6.42.00"` in machine.toml, or the installer's version picker takes another listed one. A release not listed is refused, naming the listed ones and the nearest ("the closest recipe"); `--try` takes it anyway with the nearest release's table, marked `new`.

`status`: `proven` (built and checked on a named machine), `new` (never built), `broken` (a known failure, with `why`: listed, never taken without `--try`). A default must be `proven`, or the engine says so in `--list` and the installer's summary.

**The defaults are what the lab PC has installed and proven** (gate 3), not the newest: ROOT 6.40.04, FastJet 3.5.0, YODA 2.1.4, Rivet 4.1.4, MadAnalysis 5 1.11.1, ONNX Runtime 1.29.0 (its stamps, `~/Himinbjorg/stack/.stamps/`), each December release (I-209) kept as a listed `new` release. The lab PC's digests then hold at its installed releases.

Patches: `recipes/packages/<name>/*.patch`, chosen by `when` blocks (`release = "…"` for a version-specific one, `os = "mac"` for a platform's), so one patch serves every release it fits. Each patch's content is in the digest; a patch that fails to apply stops the build naming the release and the `when` block that chose it. A helper a recipe's commands call (`{repo}/recipes/…py`) is found in its words and hashed too (I-61). The vendored-tarball rewrite in `madgraph.py` becomes a patch applied by the helper, so it is a file and hashed.

**Found while planning: the Mac's patches are the compiler's, not the releases'.** Checked in the lab PC's cached older tarballs (`~/Himinbjorg/forge/downloads/`, read only): ROOT 6.40.04's `CrashRecoveryContext.cpp:482` calls `setpriority(PRIO_DARWIN_THREAD…)` without `<sys/resource.h>`, and its `rmain.cxx` calls `std::getenv` without `<cstdlib>`, as 6.42.00's do; FastJet 3.5.0's `CompositeJetStructure.cc` has no `#include <iterator>`; MadAnalysis 5 1.11.1's `HEPData.cpp` has no `<algorithm>`; YODA 2.1.4's and Rivet 4.1.4's `pyext/build.py.in` link `libpython`. Only ROOT's `ProgramStack.cpp` is new in 6.42 (absent from 6.40.04). So going back to the older defaults keeps the Mac patches (all but that one); they are `os = "mac"` blocks across releases, each re-checked to apply to the default release in the round.

### 2. One installer

`./install.sh` (POSIX sh, at the repo's root) replaces `bootstrap.sh` and `platforms/mac/build.sh`: the Rosetta and Xcode checks, a Python (PATH, `--module`, else pixi's, fetched as base.toml pins it), then `build_stack.py`. `--slurm` stays. `heimdall u-env stack build` and `bifrost -b` call the same Python entry.

With a terminal and no arguments, it asks, each question with its current value as the default:

1. Where to put Himinbjorg: a parent folder (`~` by default); the folder itself is always named `Himinbjorg` (a path ending in `Himinbjorg` is taken as the folder itself, its parent used). The free space there is shown, and a missing or unwritable parent asked again. `$HIMINBJORG` still names the folder itself, for the shell and the engine. Then where downloads go.
2. What to build: a toolkit, or tools ticked from the list (`--toolkits` and `--list` as a menu: name, default release, other releases with their status, group, ready-made available), each "from source" or "ready-made", and a release when not the default.
3. Cores and `root_cores` (the computed defaults shown), graphics.
4. A summary: what builds, in order, what each layer changed, disk and time estimates; then build, dry run, or save only.

**Progress, drawn in place on a terminal; one line per finished item on a pipe or a log** (closes I-60):
- the base: one bar over pixi's solve and install, the package count;
- downloads, four at a time: a bar per file with its bytes, rate and time left, a total bar under them; each finished file settles above as a line with its size, `sha256 ok` and its time;
- builds: the current package's stage (unpack, each patch by name, configure, compile with objects done of all, install, check), and under it the whole: `[i/n]`, a bar weighted by each recipe's estimated minutes, elapsed, time left, the package's log. Each finished package settles as a line with its time and the patches applied.
The compile count comes from the build's own output (make's and ninja's `[k/n]`, CMake's `%`), the estimate from each recipe's time on its last proven build (recorded in its stamp).

The mock: `mock_install.py` beside this plan (sample recipes, nothing built or written; `--as mac`, `--saved`, `--fast`).

The answers are written to Himinbjorg's `machine.toml` (`[settings]` and a new `[install]`: `toolkit`, `tools`, `from`), with its comments kept as `bifrost` does now. A rerun with no arguments reads them and asks nothing; `--ask` asks again; `--answers file.toml` replays another machine's.

"The closest recipe": a tool asked by a name not a recipe's gets the nearest names offered (`did_you_mean`); a version asked as a prefix (`root=6.40`) takes the newest listed release it matches; an unlisted one is §1a's.

### 2a. Image setups

The installer's first question is **how**: native here (§2), an image, or from an image.

- **Build an image**: the same questions (what goes in, releases, cores), then `apptainer build --fakeroot` with
  `heimdall.def`, whose build runs `install.py --answers <the answers> --yes` instead of `build_stack.py` (one path for
  native and image). Then: **just the file** (asked where to write the `.sif`, default `<Himinbjorg>/images/<name>.sif`,
  or any folder when there is no Himinbjorg; nothing installed or written here but the file and its download cache), or
  **use it here** (as "from an image" with that file).
  - Preflight first: the runtime (`apptainer`, else `singularity`), `--fakeroot` (a tiny test build; else it names
    `/etc/subuid`, `/etc/subgid`, and offers the native compile), free space (25 GB while building), the CPU's
    architecture written into the labels. On a login node (`[slurm]` in machine.toml) it runs as one Slurm job, as
    `install.sh --slurm` does.
- **From an image**: a local path or `host:path` (a Host of `~/.ssh/config`, copied by `rsync`/`scp`; never a
  registry). Checked: its labels (revision, packages, built, arch) against this machine's architecture; copied into
  `<Himinbjorg>/images/`; then the shim and the rc block (`--install-shim ~/bin --shell`). No compile.
- Saved as `[install] mode = "native" | "image" | "from-image"`, `image = "<name>"`, `source = "<path or host:path>"`.
- An image runs on Linux of its own architecture only; on a Mac the modes other than native are refused with that
  reason. Points in an image pool only with the same image's (doc:images).

### 3. The options TOML

The machine's own changes stay where they are: `machine.toml`'s `[packages.<name>]`, which now accepts the same `[[packages.<name>.when]]` blocks: "if ROOT is there, give my tool these args", "on this node's compiler, that flag". A `--config` file is the same format. No new file kind.

### 4. Clutter out

| Goes | Why |
|---|---|
| `platforms/mac/{mac,conda,system}.toml` | dissolved into recipes' `when` blocks |
| `platforms/mac/build.sh`, `bootstrap.sh` | into `install.sh` |
| `toolkits/{core,generators,lab,primary}-conda.toml`, `toolkits/conda.toml` | "ready-made" is a choice of the run (`from=conda-forge`), not four files |
| `build_by_hand.txt` | drifted, 404s, no base (I-25) |
| `support/linux-pp-exphep.toml` | a removed system's row (I-59) |
| `patches/fastjet-3.5.0-*.patch` | for a stack pinned at 3.5.0; none is |
| `recipes.template.toml`, `machine.template.toml` | the installer writes machine.toml; the format doc says the rest |
| base = system: `apt_packages`, `Brewfile`, venv paths, `system.toml` | retired (gate 1; I-80) |
| TOML comments that explain a fix | into `build-fixes.md` (and a `-mac` table); a `when`'s `why` names it in one line |

## Options considered

- **Keep layer files per platform, unify their syntax only.** Less churn; but a recipe's truth stays spread over standard.toml, base.toml, mac.toml, conda.toml, and the scalar-patch problem needs its own fix. Not recommended.
- **One big file with `when` blocks.** Fewer files, but 937 lines grow and a recipe's patches stay far from it. Not recommended.
- **A TUI library for the installer.** No: the build must start on a machine with only `/bin/sh` and a Python ≥ 3.9 with no packages; `input()` prompts are enough.

## Phases (sketch, for the round)

- **P0** HEAD's breakage: the duplicate key; `pdf_sets` as gate 2 says; LHAPDF's args kept (gate 2), so P1's baseline is taken after it. One commit each, with a test that loads every TOML in `recipes/`.
- **P1** Digest baseline: `--list --digests` for `@primary` and `@lab` on Linux and `--platform mac` saved to `forge/scratch/`.
- **P2** `when` and `patches` in the engine, reading both old and new forms; digests unchanged (P1's check).
- **P3** Recipes split into `packages/`, platform and base layers dissolved into them; `optional` → `when has`; P1's check.
- **P4** Helpers and patch files in the digest (I-61): this moves digests of MadGraph only (asked at the gate).
- **P5** `install.sh` and the prompts; `heimdall u-env stack build` and `bifrost` through it; `bootstrap.sh`, `build.sh` gone.
- **P6** The Mac's pin lines (gate 4) handed to the developer in the round's report. Clutter out; docs: `recipe-format.md`, `build-fixes-mac`, platforms.md's claims, stack.md; `.plans/fixes/` deleted.

## Decision log

- 2026-12-12: the developer asked for one recipe system, one interactive installer, an options TOML, and the clutter out.
- 2026-12-12, gate 1: **one file per package** with `[[when]]` blocks and per-release patches beside it; **`base = "system"` retired** (I-80: apt, Homebrew, venv paths, `system.toml`, `Brewfile` go); the installer's answers in **`machine.toml [install]`**; digests may move **only** where patch files and helper scripts join them (MadGraph; FastJet on the Mac), every other package checked against P1's baseline.
- 2026-12-12, gate 3 (the developer's word): recipes hold **several releases with version-specific patches**, and the default is the proven older release (ROOT 6.40.04, not 6.42.00).
- 2026-12-12, gate 4: the Mac **keeps its newer releases** (ROOT 6.42.00, FastJet 3.5.3, YODA 2.1.5, Rivet 4.1.5, MadAnalysis 5 1.11.3), pinned in its own `machine.toml` `[packages.<name>] release`. Never written by the round (live state on another machine): P6 gives the developer the lines, and those releases stay listed so the pin resolves; their Mac patches keep `release` conditions that cover them.
- 2026-12-12, after the mock: the installer asks **where to put Himinbjorg** (its parent, `~` by default), never the folder's name; and it draws **download and build progress bars** (§2).
- 2026-12-12, gate 5 (images): **three modes** (native, build an image, from an image); an image **from a path or `host:path`**; building on location **preflighted, here or as a Slurm job**; **an image may be built alone, installing nothing** (the developer's addition); in round 58 as **P5b**, tested with the fake runtime; the real build end to end stays I-85.
- 2026-12-12, gate 2: LHAPDF's `--datadir` / `--with-pdfsets-path` **stay for every platform**; the lab PC's LHAPDF, Pythia8 and App_Pythia rebuild at the next ordered build (with I-209), not in this round. `pdf_sets` is **the developer's new list plus every set the recipes' checks, Whizard and the fixtures name** (`CT14lo`, `CT10`, `cteq6l1`, and those P0 finds).

## Not yet specified

- Whether `when` may also hold `kind`/`url` changes (onnxruntime's Mac URL needs `url`): assumed yes, any key.
- The `[install]` table's exact keys.

## Assumptions (correct any)

- Digests of the lab PC's installed packages must not move, but for what the gate allows.
- `install.sh` needs no network for its questions; it fetches pixi only when the build starts.
- The container image's `heimdall.def` keeps working: it calls `install.sh` non-interactively.

## Always / Never

- Always: one recipe's truth in one file; every file a build reads is in its digest.
- Never: a literal compiler triple or a Homebrew path in a recipe; rebuild the lab PC's stack without asking.

## Progress

- 2026-12-12: context read, plan written, gates 1 and 2 answered. Gate 4 answered; approved; round 58 written (P4 before P3; gate 10, `LHAPDF_DATA_PATH` from the recipe's `exports`, asked while writing it).
