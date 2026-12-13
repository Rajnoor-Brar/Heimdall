# P6 · The clutter out; the docs

Blocked by: P5 · Size: M

## P6.1 · Files out (S)

- Acceptance, each deleted with its references (`git grep -n <name> -- ':!.plans'` empty after):
  - `recipes/toolkits/{core,generators,lab,primary}-conda.toml` and `toolkits/conda.toml`: "ready-made" is the run's
    choice (`from=conda-forge`, the installer's y/n). The `conda.toml` layer's per-recipe `from` lines become the
    installer's and the engine's `from=conda-forge` default for every recipe with `conda`. A test that used
    `@core-conda` uses `packages=core from=conda-forge` (a new setting `from`, default `source`).
  - `recipes/build_by_hand.txt` (I-25's part).
  - `recipes/support/linux-pp-exphep.toml` (I-59: the removed system's row; `support.toml` in Himinbjorg stays I-59's).
  - `recipes/recipes.template.toml`: its text into `recipe-format.md`; `build_stack.py` writes an empty `recipes.toml`
    with a one-line pointer to the doc.
  - TOML comments that explain a fix (in `recipes/packages/*`, `base.toml`, `platforms.toml`): moved to the build-fixes
    pages; each `when` keeps a one-line `why`.
- Files: as named; `recipes/build_stack.py` (`from` setting), tests.
- Check: `python -m pytest -q tests/runner/test_stack_build.py tests/runner/test_recipes.py tests/runner/test_install.py -m 'not slow'`
- Log: done 2026-12-13. The five conda toolkits are deleted; the new setting `from` (`source`; `conda-forge` gives
  `from` to every recipe with `conda` no layer gave its own) replaces them, and the installer passes `from=conda-forge`
  once instead of one `<name>.from` per package (its second pass of `options()` is gone). `build_by_hand.txt`,
  `support/linux-pp-exphep.toml`, `recipes.template.toml` deleted; a new Himinbjorg's `recipes.toml` is one line
  (`build_stack.RECIPES_TOML`), and the template's text is in `recipe-format.md` (written here, not in P6.2, so the
  pointer cites a page that exists). The fix comments in the recipes, `base.toml` and `platforms.toml` became one-line
  pointers; their facts are rows of `build-fixes.md` (LHAPDF, HDF5/YODA, Pythia8, the base's ROOT libraries),
  `build-fixes-generators.md` (ThePEG/Herwig's libtool, Herwig's integers, Whizard's four) and the new
  `build-fixes-mac.md`; the platform's block has a `why`. `git grep` of each deleted name outside `.plans`: empty. Check:
  `pytest -q -m 'not slow' tests/runner/test_stack_build.py tests/runner/test_recipes.py tests/runner/test_install.py
  tests/runner/test_recipes_load.py`: 237 passed. The @primary dry run equals the post-P3 one (`n-primary.sh`) with the
  checkout's path, `-jN` and the idle-CPU count masked.

## P6.2 · The docs (M)

- Acceptance:
  - `docs/stable/setup/recipe-format.md` (new): the format, from standard.toml's old header, with `when`, `releases`,
    `default`, `status`, `patches`, `exports`, `gb`, `minutes`, the placeholders (`{cc}` `{cxx}` `{fc}`).
  - `docs/stable/setup/build-fixes-mac.md` (new): one row per fix of `.plans/fixes/build_mac.md` (§1–14), as
    `build-fixes.md`'s table: package, problem, what is done; and the patches' cause (the toolchain, not the release).
  - Updated: `stack.md` (layers: no platform files; `install.sh`; releases), `platforms.md` (the Mac's conda base built,
    what is proven, what is not: MadGraph, Whizard, Rivet's run; no Homebrew), `base.md` (one base), `toolkits.md` (no
    `-conda` kits), `fresh-machine.md`, `environment.md`, `cluster.md` (the build job), `images.md`, `verify.md`,
    `internals/layout.md`, `internals/cxx-kits.md`, `build-fixes.md` (the `code:` line), `README.md`.
  - Generated: `make docs`, `make registry`; `docs/MAP.md` lists the new pages.
  - The live doc `docs/live/recipes.md` holds what this round changed, for the crystallise.
- Check: `python -m pytest -q tests/runner/test_docs.py && heimdall docs --drift`
- Log: done 2026-12-13. `recipe-format.md` and `build-fixes-mac.md` came with P6.1. `build-fixes-mac.md` has a row
  per fix of `.plans/fixes/build_mac.md` §1–14 (§2, a network failure, as "no recipe change"), the toolchain as their
  cause, and what is proven: what was built on the Mac and what only in dry runs (ROOT's whole build, Rivet, Whizard,
  MadGraph), from that file's Verification sections. Updated: `stack.md` (the files, the layers with `platforms.toml`
  and the recipes' releases and `when` blocks, `order.toml`, `from=conda-forge`, the PDF sets' rule, the system base's
  line gone, "a new package" links the format), `platforms.md` (the Mac built in part, linking what is proven),
  `base.md` (one base), `toolkits.md` (no `-conda` kits; ready-made the run's choice), `fresh-machine.md`
  (`./install.sh` the way in, what it asks), `environment.md`, `cluster.md` (no `bootstrap.sh`), `images.md`
  (P6.1), `internals/layout.md` (`recipes/`), `build-fixes.md` and `build-fixes-generators.md` (`code:`; old paths),
  `README.md` and `recipes/README.md`. `verify.md` and `internals/cxx-kits.md` needed nothing. The live docs' "Stable
  pages need" are emptied. `make docs` (`heimdall utils build --framework docs`) and `make registry` (no change) run.
  `pytest -q tests/runner/test_docs.py`: 707 passed, 1 failed (`rt2yd`'s page, failing before the round). `heimdall docs --drift` (stable pages
  whose code changed since the last crystallise, unnamed by a live doc) then named recipe-format, build-fixes-mac,
  build-fixes-generators, images, layout and updates: the live docs' `affects` now name them, and `updates.md` gained
  mode `f` as the way to take a new image on a site. After: none of the round's pages drift; the 41 left (everyday,
  model, verify through `doctor.py`, …) are other rounds' code.

## P6.3 · `.plans/` (XS)

- Acceptance: `.plans/fixes/` deleted (every item homed in `build-fixes-mac.md`, the ledger's table); its mark
  ` · ripe to clear` set before.
- Check: `test ! -d .plans/fixes`
- Log: done 2026-12-13. Each of `build_mac.md`'s §1–14 is a row of `build-fixes-mac.md`, its environment the page's
  opening, its Verification sections "What is proven". Marked ` · ripe to clear` (its own commit), then deleted.
  Check: `test ! -d .plans/fixes` holds.
