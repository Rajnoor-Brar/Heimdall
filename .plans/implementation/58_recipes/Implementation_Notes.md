# Round 58 · Implementation notes

Each decision made off the plan: its date, step, why, and where it is stated.

- **2026-12-12 · P0.1 · `py.py` deleted.** A PLY parser table (MadGraph's UFO reader writes `parsetab`-like files into
  its working directory) was committed at the repo's root in `b5d8c250`; it shadowed pytest's `py` module, so no pytest
  ran from the root. Not in the plan; found running P0.1's check. In the commit `37efd2fa`.
- **2026-12-12 · P0.2 · `pdf_sets`: what "needed" took.** The developer's 29 sets plus the six that the repo reads
  (grep over `standard.toml`, `tests/`, `framework/schema/run.toml`): `CT14lo`, `CT10`, `cteq6l1`, `CT14nlo`, `CT18NLO`,
  `PDF4LHC21_40`. The old list's others (`CT18NNLO`, `MSTW2008lo*_nf3/nf4/nf4as5`, `nNNPDF30_nlo_as_0118_A208_Z82`) are
  read by nothing in the repo and are left out; a work dir's configs may name them (the old comment said "the configs"):
  for the developer, in `Notes.md` at the close. The `pdfsets` digest moves (`build_stack.py:775`): `changed` on the lab
  PC; its rebuild is `lhapdf install` of the added sets.
- **2026-12-12 · P0.3 · LHAPDF's sets go to `{install}/data/LHAPDF`, not `{install}/pdfs`.** Read in LHAPDF 6.5.6's
  source (the lab PC's cached tarball): `configure.ac` has no `--with-pdfsets-path` (autoconf ignores it), and
  `src/Makefile.am:34` compiles `LHAPDF_DATA_PREFIX=$(datadir)`, so `--datadir={install}/data` gives the data folder
  `{install}/data/LHAPDF`; `bin/lhapdf:242` installs into `paths()[0]`. LHAPDF's `exports` names that folder only
  (the plan said `{install}/pdfs:{install}/data/LHAPDF`). `--with-pdfsets-path` stays (gate 2: the args kept) and does
  nothing: for the developer, in `Notes.md` at the close. `pdfsets` needs no `env`: the build's environment drops
  `LHAPDF_DATA_PATH` (`clean_environment`), so `lhapdf install` takes the compiled folder.
- **2026-12-12 · P1.2 · HEAD's digests are the baseline** (the developer: "Go on, HEAD as baseline"). `baseline.py
  --compare` loads the working tree's engine and checks each stamp's digest against `baseline.tsv`'s `head` column.
- **2026-12-12 · P2.4 · the helper hash moves three digests beyond gate 7's.** Hashing the helper scripts a recipe runs
  (I-61) moves `hdf5` (`h5cc_plain.py`), `madanalysis5` and `madgraph` (`madgraph.py`, and the patch it names):
  `--compare` shows those three `MOVED`, the other 23 `same`. Taken as I-61 asks: the lab PC rebuilds all three anyway
  (P1: their stamps already differ from HEAD). `python`'s stamp is not compared (`SKIP`).
- **2026-12-12 · P2.4 · MadGraph's HEPToolsInstallers rewrite crashed on Linux.** MadGraph 3.8.1's vendored
  `OfflineHEPToolsInstaller.tar.gz` holds macOS `._*.sh` resource forks; `_patch_heptools_installers` (`b5d8c250`) read
  every `*.sh` as UTF-8 and raised `UnicodeDecodeError` on `._installBOOST.sh`, so every MadGraph build after
  `b5d8c250` would have stopped at `loop-tools`. The patch file replaces it: made from the lab PC's cached tarball by
  running the old rewrite on a scratch copy (the `._` files left out), and checked to give byte-equal files
  (`patch -p0` on a fresh copy, `diff -r`). It changes the Linux branches too, as the rewrite did (gate: nothing new).
- **2026-12-12 · P2.4 · a helper's own files are hashed with it.** `recipe.helpers()` adds each file a helper names
  under `recipes/packages/<name>/` (a `packages/…/….patch|py|sh|txt` string in its text): `madgraph.py`'s patch moves
  the madgraph and madanalysis5 digests when it changes, as the plan asked ("its hash is the helper's and the patch's").
- **2026-12-12 · P2 · code cites `doc:live-recipes`** until P6 writes `doc:recipe-format` (test_docs refuses a page
  that is not there); P6 moves the citations.
- **2026-12-12 · P4.2 · gjallarhorn.sh refuses a Himinbjorg with no base,** not only one with a venv: before, such a
  root exported a venv path and failed later in `source …/bin/activate`. It now stops at once, naming `--base`.
- **2026-12-12 · P4.2 · the image's root is modelled with a base** (test_roots): `heimdall.def` builds with
  build_stack.py, so a real image has `base/`, never `venv/`.
- **2026-12-12 · P4.3 · `launch.sh` keeps Homebrew's bash** for a Mac with no base yet (macOS's bash is 3.2): not the
  system base, a way to run the installer.
- **2026-12-12 · P3.2 · a release's table lies under the layers (options() runs twice).** P2 laid it after every
  layer, so its scalars beat a layer's: `fastjet.patch=""` (the recipe's own way to build without the SISCone patch)
  lost to the release table's `patch`. The release taken is known only after the layers, so `options()` is now a first
  pass that finds it and a second that lays the layers over each recipe at that release (`laid()`). `[[when]]` blocks
  stay over the layers, as P2.1 says. Test: `test_a_layer_wins_over_its_release_table`.
- **2026-12-12 · P3.2 · ten defaults, not six,** from P1's table (the plan's own authority): fjcontrib, Geant4, HDF5
  and Whizard are older on the lab PC too. On the Mac, the repo's defaults are now these older releases, which the
  Mac's patches (made on 6.42.00, 3.5.3, 2.1.5, 4.1.5, 1.11.3) do not fit: the Mac pins its releases in its
  machine.toml (decision "a"); P3.3 puts each Mac patch under its `release` condition, P7 gives the pin lines.
- **2026-12-12 · P3.5 · the check is `--compare`,** not `built` against the stamps' copy: the stamps already differ
  from HEAD (P1).
- **2026-12-13 · P3.3 · Linux keeps `FC=gfortran`;** `{fc}` and `{cxx}` are in the Mac's blocks only (QCDLoop's and
  Whizard's `extra`, MadGraph's `post`), as conda.toml had them. Written into the recipes' own args, they would have
  moved the lab PC's qcdloop and whizard digests (the digest hashes the words unexpanded) for no change in the build:
  conda's Linux gfortran is also `gfortran`.
- **2026-12-13 · P3.3 · a recipe's own `[[when]]` blocks lie under the layers** (the second pass lays them, at the
  release the first found); a block a layer adds is laid after the layers. Laid after every layer (P2.1), the Mac's
  `-Dcocoa=ON` came after the command line's `root.extra+=…` and beat it (`test_overrides_append_and_reach_the_environment`
  failed). Test: `test_a_recipes_own_when_blocks_lie_under_the_layers_at_their_release`.
- **2026-12-13 · P3.3 · the host is known before the layers:** the toolkits' chain, the base's conda-meta and the
  host (os, arch, compiler) are read first, so `platforms.toml`'s `compiler = "clang >=23"` block is decided where the
  platform layer is laid. The Mac's clang is read from the base's `conda-meta/clang-*.json` (unproven on a Mac:
  if conda-forge names it otherwise there, the define is not set; `--list` shows the `when` laid).
- **2026-12-13 · P3.3 · Mac patches made on one release carry its `release` condition** (YODA >=2.1.5, Rivet >=4.1.5,
  MadAnalysis 5 >=1.11.3, FastJet's iterator >=3.5.3, ROOT's ProgramStack >=6.42); LHAPDF's, HepMC3's and QCDLoop's
  recipes list one release, so none. P3.4 checks each on the older releases.
- **2026-12-13 · P3.4 · the patches on their releases** (`patch --dry-run -p0` on the lab PC's cached tarballs; "chosen":
  where the recipe's blocks pick it):

  | patch | release | chosen | result |
  |---|---|---|---|
  | blackhat-0.9.9-gcc15 | 0.9.9 | linux, mac | applies |
  | fastjet-3.5.0-siscone-thread-local-ranlux | 3.5.0 | linux, mac | applies |
  | fastjet-3.5.3-iterator | 3.5.0 | mac | applies |
  | fastjet-3.5.3-siscone-thread-local-ranlux | 3.5.0 | no | fails (3.5.3's) |
  | hepmc3-3.3.1-iterator | 3.3.1 | mac | applies |
  | lhapdf-6.5.6-mac-python | 6.5.6 | mac | applies |
  | madanalysis5-1.11.3-algorithm | 1.11.1, 1.11.3 | mac | applies |
  | qcdloop-1.9.0-mac-arm64 | 1.9.0 | mac arm64 | applies |
  | rivet-4.1.5-mac-python | 4.1.4 | mac | applies |
  | yoda-2.1.5-mac-python | 2.1.4 | mac | applies |
  | root-mac-llvm-headers | 6.40.04 | mac | applies |
  | root-6.40.04-mac-cstdlib | 6.40.04 | mac | applies |
  | root-6.42.00-mac-cstdlib | 6.40.04 | no | fails (no ProgramStack.cpp) |

  Not cached: FastJet 3.5.3, Rivet 4.1.5, YODA 2.1.5, ROOT 6.42.00 (the patches made on them by the Mac's build).
  MadGraph's patch is applied in HEPTools/ and was checked in P2.4.
- **2026-12-13 · P5.1 · the old ways in are deleted in P5.6, not P5.1.** `cli.py`'s Mac branch runs
  `platforms/mac/build.sh`, and `install.py` (which `install.sh` runs) is P5.2's: deleted now, the Mac and
  `heimdall u-env stack build` would have no working way in for four commits. They go with cli.py's change.
- **2026-12-13 · P5.1 · `HEIMDALL_BUILD_SH` is `HEIMDALL_INSTALL_SH`;** `build.sh` exports the new name until P5.6.
- **2026-12-13 · P5.1 · a Slurm job needs saved answers:** with no `--answers` and no `<Himinbjorg>/machine.toml`,
  `install.sh --slurm` refuses before writing the job (a job cannot ask).
- **2026-12-13 · P5.4 · the base's bar is read from disk, not from pixi's output.** The plan read pixi's phases from
  its output; written to a log, pixi 0.85 prints only its last line (the lab PC's `forge/logs/base.log`: "The default
  environment has been installed."). So: "solving" until `base/pixi.lock` is written, then the packages the lock lists
  against the base's `conda-meta/*.json`. Downloads into pixi's cache are not counted apart.
- **2026-12-13 · P5.4 · `docs/live/installer.md`** (`live-installer`): the installer's facts out of `live-recipes`,
  which passed test_docs' page cap (12000 bytes).
- **2026-12-13 · P5.6 · a scripted call keeps the saved answers.** `heimdall u-env stack build packages=…`, `bifrost`'s
  login-node job and any `--yes packages=…` build that set without asking and without writing `[install]`: the
  person's answers are theirs, not the last script's. `--dry-run` alone writes nothing.
- **2026-12-13 · P5b.2 · the image's build is `recipes/images.py`**, not `framework/runner/image.py` as the plan's Files
  say: the installer runs on Python 3.9 before any stack, and `image.py` reaches `paths.py`, which needs 3.11's
  `tomllib`. `image.py` keeps the listing, the labels, `image_path` and `inside()`; `heimdall u-env image build` execs
  `install.py --mode image --yes`. The image's label `heimdall.arch` is written in `%post` (`$APPTAINER_LABELS`), as
  `%labels` cannot run `uname -m`.
- **2026-12-13 · P5b.2 · a login node, asked interactively**, is offered `./install.sh --slurm` (the answers saved),
  not submitted by the installer: the job's time and partition are `install.sh --slurm`'s to take. The CLI's
  `heimdall u-env image build` on a login node submits through `site.submit_build`, as the plan says.

- **P7.1 · `cli_parse.py` back to 800 lines.** The fast suite's `test_sizes::test_each_file_is_one_job` failed: P5b's
  `--here` and a description line took `framework/runner/cli_parse.py` from 800 to 802 (the cut rule's limit is 800).
  The image command's description is rewrapped to three lines, its meaning kept; not a `LEFT` entry (that is the
  developer's).

- **After P7 · the bootstrap's pixi is a throwaway in `~/.pixi`** (2026-12-13, the developer: "start with disposable
  ~/.pixi then setup properly in Himinbjorg"). install.sh fetched pixi into a Himinbjorg it guessed
  (`$HIMINBJORG` or `~/Himinbjorg`) before the questions chose one; another choice left a stray `~/Himinbjorg/forge/`
  and fetched pixi twice. Now: Himinbjorg's own pixi when a build set it up, else `~/.pixi` (marked
  `.heimdall-bootstrap`); `install.settle` sets pixi up in the chosen Himinbjorg before the build (the archive copied,
  `forge/pixi/`, `bootstrap-python`), runs the build on it and removes the marked `~/.pixi`. Someone's own `~/.pixi`
  gains only `bin/heimdall-python`, removed by the build. `build_stack.place_pixi`, `pixi_python` factored from
  `make_base`. Replaces V513 (live-installer's Decisions, for the crystallise).
