# Round 58 · One recipe system, one installer

Source: [design 28](../../design_plans/28_recipes/00_Plan.md), approved 2026-12-12 by the developer's order "make
implementation plan 58", with `.plans/fixes/build_mac.md` (the Mac's 14 fixes; deleted in P6.3, homed in `build-fixes-mac`) and the mock
[`mock_install.py`](../../design_plans/28_recipes/mock_install.py) (how the installer looks and acts).

Status: **written 2026-12-12; not ordered built.**

## The gate (answered 2026-12-12)

1. **One file per package**, `recipes/packages/<name>.toml`, its patches in `recipes/packages/<name>/`; differences by
   `[[when]]` blocks (`os`, `arch`, `release`, `has`, `compiler`). The platform and base layers dissolve into them.
2. **Several releases per recipe**, `[releases."<v>"]` with `sha256`, `status` (`proven`, `new`, `broken`) and what only
   that release needs, and a `default`. **The defaults are the lab PC's installed releases** (ROOT 6.40.04, FastJet 3.5.0,
   YODA 2.1.4, Rivet 4.1.4, MadAnalysis 5 1.11.1, ONNX Runtime 1.29.0); December's stay listed as `new`.
3. **`base = "system"` retired** (I-80): apt, Homebrew, the venv, `system.toml`, `Brewfile`.
4. **One installer**, `./install.sh` (POSIX sh) in front of a Python front end, interactive on a terminal. Its answers in
   **`machine.toml [install]`**; a rerun asks nothing; `--ask` asks again; `--answers FILE` replays.
5. **Where Himinbjorg goes is asked as its parent** (`~` by default); the folder is always named `Himinbjorg`.
6. **Progress bars**: the base, downloads (per file and total: bytes, rate, time left), builds (stage, objects, the whole
   weighted by minutes) drawn in place on a terminal; one line per finished item elsewhere (I-60).
7. **Digests**: only MadGraph's (its helper hashed) and FastJet's on the Mac (its second patch hashed) may move by this
   round's engine change; every other package's must not (P1's baseline).
8. **LHAPDF's `--datadir` / `--with-pdfsets-path` stay, for every platform.** The lab PC's LHAPDF, Pythia8, App_Pythia
   rebuild at the next ordered build, not in this round.
9. **`pdf_sets`**: the developer's new list plus every set the recipes' checks, Whizard and the fixtures name.
10. **`LHAPDF_DATA_PATH` follows the recipe**: a recipe's `exports` are written at install into `stack/.stamps/exports`,
    which `env/heimdall_env.sh` reads; the old `share/LHAPDF` stays when the file has no entry (today's lab PC unchanged).
11. **The Mac keeps its newer releases**, pinned in its own `machine.toml`; the round gives the developer the lines.
12. **Image setups** (gate 5, 2026-12-12): the installer's first question is the mode: native, build an image (just
    the file, or used here too), or from an image (a path or `host:path`); building is preflighted and runs here or as
    a Slurm job. Tested with the fake runtime; the real build end to end stays I-85 (its downloads are ask-first).

Assumptions that stand:

- `heimdall.def` (the image) keeps calling `build_stack.py` directly, non-interactively; it is the engine's CLI and stays.
- The downloads folder stays `forge/downloads/` by default (I-57's move is its own, with the developer's yes); the
  installer's question sets a new `downloads` setting, default `{machine}/forge/downloads`.
- A `[[when]] has = …` block may set only `args` and `extra`, as `optional` did (it resolves at build time, when the
  run's set is known); every other condition resolves when the layers are laid, before validation.
- `build_stack.py` stays the engine and its CLI; new code goes into sibling modules (`recipes/recipe.py`,
  `recipes/install.py`, `recipes/progress.py`) imported with `HERE` on `sys.path`.

## Found while planning

- **HEAD does not load:** `standard.toml:435` sets `release` twice (`tomllib`: "Cannot overwrite a value"). Every
  `test_stack_build` test fails at import of the recipes; the fixes file's "N passed" predates it.
- **`pdf_sets` lost needed sets** in `b5d8c250`: `CT14lo` (Pythia8's and pdfsets' checks, `standard.toml:226,785`; the
  Demo fixtures; `framework/schema/run.toml`), `CT10`, `cteq6l1` (Whizard, `standard.toml:421`).
- **`LHAPDF_DATA_PATH`** is `stack/LHAPDF/share/LHAPDF` in `env/heimdall_env.sh:271`; LHAPDF's new args put data in
  `{install}/data` and sets in `{install}/pdfs`. The framework's PDF lookup (`framework/tools/lhapdf/provider.py:30`)
  and `lhapdf install` read the variable (gate 10).
- **Patches are applied four ways** (`patch`, `pre` running `patch`, `pre` running `sed`, a helper rewriting files);
  only `patch` is hashed (`build_stack.py:779`). `optional` is in the digest (`build_stack.py:770`): `[[when]] has`
  must resolve to the same `optional` dict for hashing.
- **The Mac's patches are the toolchain's, not December's releases'** (design 28 §1a): the lab PC's cached tarballs of
  ROOT 6.40.04, FastJet 3.5.0, MadAnalysis 5 1.11.1, YODA 2.1.4, Rivet 4.1.4 carry the same faults. Only ROOT's
  `ProgramStack.cpp` is new in 6.42. The cache (`~/Himinbjorg/forge/downloads/`) lets P3 check each patch on each listed
  release by `patch --dry-run`, read only.
- **The lab PC's stamps** (`~/Himinbjorg/stack/.stamps/<name>-<release>`, one digest each; 30 packages) are at the older
  releases; HEAD's recipes are at December's. Whether each stamp's digest equals its recipe at the commit that last had
  that release is unknown until P1.
- **Five ways in** to a build: `build_stack.py`, `bootstrap.sh`, `platforms/mac/build.sh`, `heimdall u-env stack build`
  (`cli.py:405-415`, `build.sh` on a Mac), `bifrost -b|-c` (`bifrost.py:284`); `site.builder_python()`
  (`site.py:98`) and the Slurm build job (`site.py:122-131`) are the login node's.
- `build_stack.py` is 1829 lines (code.md: over 800 opens "One job:"). It already has a `Progress` class
  (`build_stack.py:999`: a spinner and a three-line log window on stderr) and a 4-thread `fetch()` (`:1151`) with no
  byte counts.
- **What names the moved files** (outside `.plans/`): `docs/reference/keys.md`, `docs/reference/settings/stack.md`
  (generated), `docs/stable/internals/{cxx-kits,layout}.md`, `docs/stable/setup/{base,build-fixes,build-fixes-generators,
  cluster,environment,fresh-machine,images,platforms,stack,toolkits,verify}.md`, `framework/runner/{bifrost,cli,doctor,
  hepfiles,site}.py`, `gjallarhorn.sh`, `launch.sh`, `README.md`, `recipes/platforms/container/heimdall.def`,
  `tests/runner/{test_bootstrap,test_docs,test_image,test_stack_build}.py`.
- Overlaps: I-55 (the stack builder as a library) and I-56 (one stack registry) are advanced by the new modules, not
  closed. I-209 (December's releases unproven) is unchanged: they become listed `new` releases.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P0](P0_head.md) | HEAD loads; `pdf_sets`; `exports` and `LHAPDF_DATA_PATH` | test_stack_build, test_recipes_load pass | — | S |
| [P1](P1_baseline.md) | the lab PC's stamps against their recipes: the baseline | the report in `forge/scratch/round58/` | P0 | S |
| [P2](P2_engine.md) | `[[when]]`, `[releases]`, `default`, `patches`, helpers in the digest | test_recipes; P1's digests unchanged | P1 | M |
| [P4](P4_system_base.md) | `base = "system"` retired (before P3: the base's tables then go into the recipes unconditionally) | test_stack_build, test_bifrost, test_doctor | P2 | M |
| [P3](P3_recipes.md) | `recipes/packages/`; layers dissolved; defaults to the lab PC's; patches per release | P1's check; every patch `--dry-run` on its releases | P4 | L |
| [P5](P5_installer.md) | `install.sh`, `recipes/install.py`, progress, `[install]`; cli and bifrost through it | test_install; a scripted session | P3 | L |
| [P5b](P5b_images.md) | the installer's modes: build an image (alone or used here), from an image | test_install, test_image with the fake runtime | P5 | M |
| [P6](P6_clutter_docs.md) | clutter out; docs; `.plans/fixes/` deleted | test_docs; `make docs` clean | P5b | M |
| [P7](P7_suites.md) | the suites; the report with the Mac's pin lines | fast, then slow, alone | P0–P6 | — |

⏸ **Milestone:** after P1, stop **only if** a stamp other than LHAPDF's and pdfsets' does not match its recipe at
its release. Then the lab PC would rebuild that package whatever this round does: report the list and wait. Otherwise
run on.

## How a step is done

- Read the step's files first. A test that fails on the old code, then the code, then the step's named check.
- One concern per commit, staged by named paths (never `-a`, never `-A`). Each commit carries the live doc
  [live/recipes](../../../docs/live/recipes.md), written in P0 and grown each phase.
- Run under `source gjallarhorn.sh` and `taskset -c 0-5 nice -n 10`, after `pgrep -af pytest` shows no other session's.
- A step's quick check: `python -m pytest -q tests/runner/<files> -m 'not slow'`. Never `make test`.

**Stop rule:** a check that fails outside the step's scope becomes an `Implementation_Issues.md` entry with its output.
The step is marked `blocked`; the round goes on with the steps that do not need it.

## Always / Never

- Always: one recipe's truth in one file; every file a build reads (recipe, patch, helper) is in its digest.
- Always: P1's check after every phase from P2 on: every matched stamp's package hashes as its stamp.
- Always: `--dry-run` of `@primary` on Linux is compared before and after P2 and P3; a difference is explained in
  `Implementation_Notes.md` or fixed.
- Never build, rebuild or `--rebuild` anything; never run `build_stack.py` without `--dry-run`, `--list`, `--toolkits`
  or `--check-urls` off a scratch root. Never `--base` or `--update-base` on `~/Himinbjorg`.
- Never write in `~/Himinbjorg` (`machine.toml`, `recipes.toml`, `stack/`, `base/`, `forge/downloads/`): read only.
  Tests write `forge/scratch/` only.
- Never a literal compiler triple or a Homebrew path in a recipe.
- Never push.

## Decision log

- 2026-12-12: gates 1–4 and the mock's two changes (design 28's log); gate 10 asked while writing this round.
- 2026-12-12: `[[when]] has` limited to `args` and `extra` (assumption 3), so it hashes as `optional`.
- 2026-12-12: P4 runs before P3 (order P0, P1, P2, P4, P3, P5, P6, P7), so P3 moves base.toml's tables into the recipes with no system base left to break.
- 2026-12-12: `build_stack.py` stays the engine's CLI (the image's path); the installer is a front end.

## The ledger

**Design 28** (`00_Plan.md`):

| Item | Home |
|---|---|
| §1 one file per package, `[[when]]` | P2.1, P3.1–P3.3 |
| §1 `patches` a list, hashed; helpers hashed (I-61) | P2.3, P2.4 |
| §1 `{fc}` `{cc}` `{cxx}` placeholders | P2.5, P3.3 |
| §1 digests stay put | P1, P2.6, P3.5 |
| §1a several releases, `default`, `status`, refusal with the nearest, `--try` | P2.2, P3.2 |
| §1a defaults the lab PC's; December's `new` | P3.2 |
| §1a Mac patches re-checked per release (P3a) | P3.4 |
| §2 `install.sh`; Python from PATH, `--module`, pixi; `--slurm` | P5.1 |
| §2 the four questions; parent folder; free space | P5.2 |
| §2 tools menu, ready-made, releases, "the closest recipe" | P5.2 |
| §2 summary; build / dry run / save / quit | P5.3 |
| §2 progress bars (I-60) | P5.4, P5.5 |
| §2 `[install]` in machine.toml; `--ask`; `--answers` | P5.3 |
| §2 `heimdall u-env stack build`, `bifrost -b` through one entry | P5.6 |
| §2a image modes, image alone, from `host:path`, preflight, Slurm job | P5b.1–P5b.4 |
| §3 machine.toml `[[packages.<n>.when]]` | P2.1 |
| §4 clutter table | P4 (system base), P6.1 |
| §4 reasons into build-fixes docs | P6.2 |
| Phases P0–P6 | P0–P6 here |

**`.plans/fixes/build_mac.md`** (each fix kept, moved into its recipe, its reason into `build-fixes-mac`):

| § | Fix | Home |
|---|---|---|
| 1 | LHAPDF python link | P3.3, P3.4, P6.2 |
| 2 | pdfsets download (no code) | P6.2 (a row: transient network, `verify.py`'s 110-character cut) |
| 3 | HepMC3 `<iterator>` | P3.3, P3.4 |
| 4 | FastJet `<iterator>` via `pre` | P2.3 (`patches` list), P3.3 |
| 5 | binutils vs cctools in the base | P6.2 (already in `base.toml`; reason moved) |
| 6, 8, 10 | ROOT LLVM headers, `ProgramStack.cpp`, `rmain.cxx` | P3.3, P3.4 (`release >= 6.42` for ProgramStack) |
| 7 | libuuid Linux-only | P6.2 |
| 9 | `runtime_cxxmodules=OFF` | P3.3 |
| 10 | `_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23` | P3.3 (`compiler = "clang >=23"` block in base env) |
| 11 | YODA, Rivet python link and install name | P3.3, P3.4 |
| 12 | MadAnalysis 5 `<algorithm>`; `patch -d` for unpack | P3.3, P3.4; the engine fix stays |
| 13 | QCDLoop arm64 config; gfortran names | P3.3 (`arch`), P2.5 (`{fc}`) |
| 14 | MadGraph HEPToolsInstallers | P2.4 (hashed helper), P3.3 |

**Issues:**

| Issue | Home |
|---|---|
| I-25 `build_by_hand.txt` part | P6.1 (the other retirements stay in I-25) |
| I-59 support row | P6.1 (the old row dropped; `support.toml` in Himinbjorg stays I-59's) |
| I-60 download progress | P5.4 |
| I-61 helpers in the digest | P2.4 |
| I-80 retire `base = "system"` | P4 |
| I-82 the Mac on the conda base | Postponed: the rebuild and suites there are the developer's |
| I-222 `bootstrap.sh --slurm` `--exclude` | P5.1 (`--sbatch ARGS`) |
| I-55, I-56 | overlap, not closed (Found while planning) |
| I-85 a real Apptainer image | Postponed: the installer's image modes are built and tested with the fake runtime; a real build downloads Ubuntu and the stack (ask-first) |
| I-209 | unchanged (December's releases listed `new`) |

## Progress

- 2026-12-12: written.
- 2026-12-12: ordered built ("Implement"). P0.1 done (`37efd2fa`). Paused at P0.2 by the developer ("Wait"); gate 5 (images) answered, P5b added.
- 2026-12-12: P0 done (`37efd2fa`, `9b31bc98`, `05bf8656`). P1 run: **⏸ at its milestone**: 24 of the lab PC's 26 stamps already differ at HEAD (Implementation_Issues). Waiting for the developer.
- 2026-12-12: the developer: "Go on, HEAD as baseline". P2 done: the engine reads `[releases]`, `[[when]]`, `patches`, hashes helpers, fills `{cc}` `{cxx}` `{fc}`; baseline holds but for the three helper moves (Implementation_Notes); dry runs byte-equal. Next: P4.
- 2026-12-12: P4 done (the system base retired; framework and tests follow). Fast suite: 4880 passed; 12 failed: 7 from HEAD (Implementation_Issues), 5 docs fixed, rt2yd before. Next: P3.
- 2026-12-13: P3.1 (`433711f9`), P3.2 (`18943389`) and P3.3 done: one file per recipe, releases listed with the lab PC's as default, the Mac's and the base's layers folded into the recipes (`recipes/platforms.toml` for the rest). Linux dry runs byte-equal; baseline moves only P3.2's five. Next: P3.4.
- 2026-12-13: P3.4, P3.5 done: every Mac patch applies on each cached release it is chosen for (ROOT's `<cstdlib>` fix remade for 6.40.04; the newer releases' conditions dropped); the baseline holds. P3 done. Next: P5.
- 2026-12-13: P5 done (`a74fe552`, `6ffca663`, `0fbabb97`, `1fee34a3`, `38dd0dbb`, P5.7): `./install.sh` and `recipes/install.py` ask, sum up, save `[install]` and run the engine with its progress drawn; `heimdall u-env stack build` and the build job go through it; the old scripts are gone. The scripted session ran under a terminal and through a pipe, both exit 0, and turned up two fixes (key order in `set_value`; "time not known"). Next: P5b.
- 2026-12-13: P5b done: the installer asks the mode first (native, build an image, from an image); the image build moved to `recipes/images.py` (the installer runs on 3.9, the framework needs 3.11), and `heimdall u-env image build` is the installer's image mode, a job on a login node; from an image is checked (heimdall.arch) before anything is written, then copied and shimmed. Next: P6.
- 2026-12-13: P6 done (`6026041b`, `a1945a08`, `65f82d99`, P6.3): the conda toolkits, `build_by_hand.txt`, the template and the system base's support row gone (`from=conda-forge` the run's choice); the fix comments are rows of the build-fixes pages, `recipe-format` and `build-fixes-mac` new; the setup pages follow; none of the round's pages drift; `.plans/fixes/` deleted. Next: P7.
- 2026-12-13: P7 done. Fast: 5103 passed, 9 failed (8 known before the round; `test_sizes`, this round's, fixed in `8bc2b1f1`); slow: 173 passed. The report given. **Round 58 done**; it closes into `.plans/Issues.md` and `Notes.md` at the review's end.
