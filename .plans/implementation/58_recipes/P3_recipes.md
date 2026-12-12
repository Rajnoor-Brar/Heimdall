# P3 · The recipes: one file each, the layers dissolved, the lab PC's releases the defaults

Blocked by: P4 · Size: L

## P3.1 · `recipes/packages/<name>.toml` (M)

- Acceptance:
  - Each of `standard.toml`'s 56 `[packages.<name>]` tables becomes `recipes/packages/<name>.toml` (its keys at the top
    level), its patches moved into `recipes/packages/<name>/` by `git mv`.
  - Build order, today standard.toml's file order (`chosen_of`, `plan()`), becomes an explicit `recipes/order.toml`
    (`order = [...]`), read by the engine; a package file not in it, or a name in it with no file, is refused.
  - `standard.toml` keeps only what makes it a toolkit (`description`, `[standard]`); `STANDARD`'s recipe loading
    (`options()` `:364`) reads `packages/` instead. A machine's `recipes.toml` is read as now.
  - `env/packages.sh` regenerated (`make registry`), unchanged in content.
  - The format's spec, standard.toml's header (`:1-58`), moves to `docs/stable/setup/recipe-format.md` (P6.2 writes it;
    here the header is replaced by a line naming the doc).
- Files: `recipes/packages/*` (new), `recipes/order.toml`, `recipes/toolkits/standard.toml`, `recipes/patches/*` (moved),
  `recipes/build_stack.py` (`STANDARD`, `options()`, `--packages-sh`), `tests/runner/test_stack_build.py`,
  `tests/runner/test_recipes_load.py`.
- Check: `python -m pytest -q tests/runner/test_stack_build.py tests/runner/test_recipes.py tests/runner/test_recipes_load.py -m 'not slow'`
  and P2.6's check.
- Log: 2026-12-12 done. `forge/scratch/round58/split.py` wrote the 56 files: each loads equal to its old table, the
  order equal to the file's. One comment moved by hand (ROOT's 6.42 note sat above hdf5's table). `shipped()` reads
  them (`ORDER`, cached per run); `--packages-sh` unchanged in output. Patches `git mv`'d into
  `recipes/packages/<name>/`; recipes name them bare, `mac.toml` by path. The format's header is in the live doc until
  P6.2 (doc:recipe-format, cited as doc:live-recipes till then). `--compare` as P2's; dry runs differ only in the
  patch paths. Tests: 203 passed; test_docs: rt2yd only.

## P3.2 · Releases and defaults (M)

- Acceptance:
  - For each package P1 found installed at a release older than HEAD's: `default` = the installed release, with its
    `sha256` (`git show <P1's commit>`) and `status = "proven"`; HEAD's release listed with its `sha256`,
    `status = "new"`, and every key that differs between the two recipes (P1.1's `differs` column) in the newer
    release's table, so the default resolves to the recipe the lab PC built.
  - Expected from the stamps: ROOT 6.40.04 / 6.42.00, FastJet 3.5.0 / 3.5.3, YODA 2.1.4 / 2.1.5, Rivet 4.1.4 / 4.1.5,
    MadAnalysis 5 1.11.1 / 1.11.3, ONNX Runtime 1.29.0 / 1.32.0. P1's table is the authority.
  - Every other package: its one release as `default`, `status = "proven"` if a stamp exists for it, else `"new"`.
  - FastJet: the SISCone patch for 3.5.0 (`fastjet-3.5.0-siscone-thread-local-ranlux.patch`) and 3.5.3 each in their
    release table.
- Files: `recipes/packages/*.toml`, tests.
- Check: P2.6's check: every `match` row of P1 still matches; `--list @primary` shows the defaults above.
- Log: 2026-12-12 done (`forge/scratch/round58/releases.py`). Ten older on the lab PC, not six: also fjcontrib 1.104,
  Geant4 11.4.2, HDF5 2.2.0, Whizard 3.1.8. Their old recipes (`df8410a27a`; ONNX Runtime's `276d1b08a2`) differ from
  today's only in `release`, `sha256`, ROOT's args (6.40.04: `builtin_pcre`; 6.42.00: `builtin_civetweb`,
  `builtin_vdt`), FastJet's patch (each release its own), MadAnalysis 5's `base` (kept common: six, requests). Every
  other recipe: `default` and one table (its `sha256`, its `status` if `new`). The resolved recipes (scratch
  `resolved.py`, Linux and Mac) differ from before only in those ten and an explicit `status = "proven"` (not in the
  digest). `--compare`: fastjet and root move too (their defaults are now what the lab PC built). The engine change
  this needed: Implementation_Notes. 250 passed.

## P3.3 · The platform and base layers into the recipes (M)

- Acceptance:
  - `platforms/mac/mac.toml`'s `[packages.*]` → `[[when]] os = "mac"` blocks in each recipe (with `why` lines naming
    `build-fixes-mac`); its `[settings]` (`graphics`, `setup_extra`) → a new `recipes/platforms.toml` holding
    `[mac.settings]` and `[mac.env]`, laid where the platform layer is today.
  - `platforms/mac/conda.toml`: the `FC`/`F77` and MadGraph compiler words → `{fc}` / `{cxx}` in the recipes themselves
    (no `when` needed: right on every platform); ThePEG's and Herwig's `-lc++` → `os = "mac"`; its `[env]`'s
    `_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23` → `platforms.toml` `[mac.env]` under a compiler condition
    (`compiler = "clang >=23"`).
  - FastJet's `pre` running `patch` → a `patches` entry in its `os = "mac"` block.
  - QCDLoop's patch: `os = "mac"`, `arch = "arm64"`.
  - ROOT: `mac-llvm-headers.patch` (CrashRecoveryContext, rmain) for every release on the Mac; `ProgramStack.cpp`'s hunk
    split into `mac-llvm-programstack.patch` under `release = ">=6.42"`.
  - `base.toml`'s `[packages.*]` (ROOT's xrootd `pre`, YODA/Rivet/Pythia8/ThePEG/Herwig `--with-*={base}`, the libtool
    `sed`, Whizard's `GPROF`) → each recipe, unconditional (the base is the only base after P4). `base.toml` keeps
    `[pixi]`, `[base]`, `[settings]`, `[env]`.
  - `platforms/mac/{mac,conda}.toml` deleted; the engine's platform layer (`options()` `:454-466`) reads
    `platforms.toml`.
- Files: `recipes/packages/*`, `recipes/platforms.toml` (new), `recipes/base.toml`, `recipes/platforms/mac/*.toml`,
  `recipes/build_stack.py`, tests (`test_the_mac_overlay`, `test_the_mac_on_the_conda_base_needs_no_homebrew`,
  `test_the_macs_fixes_are_recipe_lines`, `test_a_platform_is_laid_only_where_it_is`).
- Check: the mac dry run (`--platform mac --arch arm64 --dry-run packages=@primary`) equals P1's `dryrun-mac-before.sh`
  but for lines this step explains: the patch paths, FastJet's patch now a `patch` line, `{fc}`'s value. P2.6's check.
- Log: 2026-12-13 done. Linux dry runs (@primary, @lab) byte-equal to HEAD's (`-jN` and `{cores}` masked); `--compare`
  moves only P3.2's five. The Mac dry run (`--platform mac --arch arm64`, the newer pins) differs from HEAD's in the
  explained lines only: FastJet's iterator patch a `patch -d` line; ROOT's patch split (headers, then ProgramStack from
  6.42); `{fc}`/`{cxx}` are `gfortran`/`c++` without a base (the triples with one: the conda Mac test models its
  activation); libc++ 23's define only where the base's clang is 23 or later (none in a scratch root). Two departures,
  in Implementation_Notes: Linux keeps `FC=gfortran` (the Mac's `{fc}` is in its block), and a recipe's own `when`
  blocks lie under the layers. 941 passed (stack, recipes, load, docs, bifrost, doctor, image), rt2yd's from before.

## P3.4 · Each patch on each release it is chosen for (S)

- Acceptance: for every `patches` entry and every listed release whose `when` blocks choose it, `patch --dry-run -p0`
  applies cleanly to that release's tarball. A patch that does not apply to a default release is remade for it
  (a separate file under its `release` condition), the original kept for the release it was made on.
- Tarballs: the lab PC's cache (`~/Himinbjorg/forge/downloads/`, read only, extracted into `forge/scratch/round58/src/`);
  one not cached is listed in `Postponed.md` as unchecked (no download: ask-first).
- Files: patches as needed; a script `forge/scratch/round58/patches.py` (not committed); its table into
  `Implementation_Notes.md`.
- Check: `python3 forge/scratch/round58/patches.py` (every row `applies`, or `not cached`)
- Log: 2026-12-13 done. `patches.py`'s table (Implementation_Notes): every patch chosen on a cached release applies;
  each that fails is on a release it is not chosen for. The Mac patches made on the newer releases (YODA, Rivet,
  MadAnalysis 5, FastJet's iterator) apply to the older defaults too: their `release` conditions are gone. ROOT's
  `rmain.cxx` hunk did not apply to 6.40.04 (no `<cstdio>` line; it calls `std::getenv` all the same): remade as
  `root-6.40.04-mac-cstdlib.patch` (`release = "<6.42"`); 6.42's ProgramStack and rmain hunks are
  `root-6.42.00-mac-cstdlib.patch`. Not cached, unchecked here (Postponed): the newer releases' own runs.

## P3.5 · The baseline holds (XS)

- Note (2026-12-12): the stamps already differ from HEAD's digests (P1, the developer's "HEAD as baseline"): the check
  is `baseline.py --compare`, not `built` against the stamps' copy.
- Check: P2.6's, and `--list @primary` on Linux shows every package at the lab PC's release, `built` against a copy
  of the lab PC's `.stamps/` in a scratch root (`cp -r ~/Himinbjorg/stack/.stamps forge/scratch/round58/root/stack/`),
  but LHAPDF and pdfsets (`changed`, gates 8–9).
- Log: 2026-12-13 done. `--compare`: 21 of 26 the same; the five that move are P3.2's (fastjet and root: the default
  is now the lab PC's own recipe at that release; hdf5, madanalysis5, madgraph: helper hashing, P2.4). Every one of the
  lab PC's 26 stamps is at its recipe's default release (`options()` on Linux, @primary). `@lab` dry run byte-equal.
