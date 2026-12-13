# P5 · The installer

Blocked by: P3 · Size: L

The mock (`.plans/design_plans/28_recipes/mock_install.py`) is the look: its questions, wording, tables, summary and
progress lines are what the real one shows. It reads the real recipes now, and builds.

## P5.1 · `./install.sh` (M)

- Acceptance:
  - POSIX sh at the repo's root. In order: refuse Rosetta on Apple Silicon and a Mac without Xcode's tools (`build.sh:24-28`);
    find a Python ≥ 3.9 (`bootstrap.sh`'s search: `$HEIMDALL_PYTHON`, `python3.14`…`python3.9`, `python3`; each
    `--module`; else pixi's Python, pixi fetched as `base.toml [pixi]` pins it, checked by sha256); then
    `exec "$PY" recipes/install.py "$@"`.
  - `--slurm --time T [--partition P] [--account A] [--cpus N] [--sbatch ARGS]` as `bootstrap.sh`'s, the job running
    `install.py --answers <machine.toml> --yes` (no questions in a job). `--sbatch` passes words to `sbatch` (I-222).
  - `-h` prints its header.
  - `recipes/bootstrap.sh` and `recipes/platforms/mac/build.sh` deleted; `recipes/platforms/mac/launch.sh` kept (the
    shell, not the build).
- Files: `install.sh` (new), `recipes/bootstrap.sh`, `recipes/platforms/mac/build.sh`, `tests/runner/test_install.py`
  (from `test_bootstrap.py`: its 10 tests moved and pointed at `install.sh`).
- Seam: `sh install.sh` with `PATH` of fake Pythons, as `test_bootstrap.py` does.
- Check: `python -m pytest -q tests/runner/test_install.py`
- Log: 2026-12-13 done but the deletions: `install.sh`, `tests/runner/test_install.py` (test_bootstrap's 10 tests
  pointed at it, the job's `--yes --answers`, `--sbatch`, and two new: no saved answers refused, `HEIMDALL_INSTALL_SH`).
  `bootstrap.sh`, `build.sh` and `test_bootstrap.py` are deleted in P5.6, with cli.py's Mac branch (Implementation_Notes).
  27 passed (install, bootstrap); the Mac preflight's test renamed.

## P5.2 · `recipes/install.py`: the questions (M)

- Acceptance, as the mock:
  - The header (host, CPUs, memory, base, compiler).
  - 1/4 where: "put Himinbjorg in [~]"; a path ending `Himinbjorg` taken as the folder; a missing or unwritable parent
    asked again; free space shown; then downloads, default `{Himinbjorg}/forge/downloads` (a new setting `downloads`,
    read by `context()`'s `stash` `:697`).
  - 2/4 what: a toolkit, tools, or both; the toolkits from `--toolkits`; the tools table from the recipes (default
    release and status, other releases, group, ready-made); numbers, ranges, names; `did_you_mean` for a typo (the
    framework's, or `difflib` if the framework cannot be imported); what is needed added and said; ready-made y/n;
    releases `name=version` with §P2.2's rules.
  - 3/4 how: `cores`, `root_cores` (each showing what 0 gives now), `graphics`.
  - On a pipe (no terminal) and no answers: refuse, naming `--answers` and `key=value`; never hang on `input()`.
- Files: `recipes/install.py` (new; one job: the questions and the summary), `tests/runner/test_install.py`.
- Seam: `install.main(argv, ask=<scripted answers>)` (an `ask` callable, the default `input`), a scratch root.
- Check: `python -m pytest -q tests/runner/test_install.py`
- Log: 2026-12-13 done, with P5.3 (one commit: the installer's interaction). `install.main(argv, ask, run)`; a typo's
  near names from `difflib` (the framework is not importable before the base exists). Release words take the run's
  packages only. 20 passed (test_install).

## P5.3 · The summary, the choice, `[install]` (S)

- Acceptance:
  - 4/4: each package, release, status, from, what this host's `when` blocks add (patches by name, args), `(needed)`;
    size and time from each recipe's `gb` and `minutes` keys (new, optional, not in the digest; absent: not counted, and
    the total says "at least"); a warning for `new` releases and for free space below the estimate.
  - `b`/`d`/`s`/`q`. `d` runs the engine's `--dry-run`; `b` the build; `s` saves only.
  - Saved into `<Himinbjorg>/machine.toml`: `[install] toolkit, tools, from`, `[settings] cores, root_cores, graphics,
    downloads`, and `[packages.<n>] release` for a release not the default. Comments kept, as `bifrost.set_list` /
    `set_key` do (`bifrost.py:67-107`: reuse them, moved to `recipes/` if the framework is not importable). The file
    written from `machine.template.toml` when missing.
  - `MACHINE_TABLES` gains `install`.
  - A rerun with `[install]` asks nothing, prints the summary, and takes `b` (or `--yes`); `--ask` asks with the saved
    answers as defaults; `--answers FILE` reads another `machine.toml`'s `[install]` and `[settings]`.
- Files: `recipes/install.py`, `recipes/build_stack.py` (`MACHINE_TABLES`), tests.
- Check: `python -m pytest -q tests/runner/test_install.py tests/runner/test_stack_build.py -k machine`
- Never: a test writes a real `~/Himinbjorg/machine.toml`.
- Log: 2026-12-13 done with P5.2. `gb` and `minutes` are recipe keys, but no recipe gives them yet: the summary
  says "at least" and how many it could not count (Postponed: real values, from P5.5's recorded minutes). `[install]`
  is in `MACHINE_TABLES` and the template. The engine runs in this process's place (`os.execv`).

## P5.4 · Download progress (S, I-60)

- Acceptance:
  - `download()` (`build_stack.py:1119`) reports bytes as they come (`Content-Length` and a resumed `.part`'s size) to a
    `progress` object; `fetch()`'s four threads share it.
  - On a terminal (stderr, not `HEIMDALL_PLAIN`): a bar per live file (bytes, total, rate, time left) and a total bar,
    redrawn in place; a finished file settles as `✓ name-release  size  sha256 ok  time`. Off a terminal: that settled
    line only. A file without `Content-Length`: bytes and rate, no bar.
  - pixi's base step: one line with pixi's own progress hidden behind a bar of its phases (solve, download, link) read
    from its output; off a terminal, its lines as now.
- Files: `recipes/progress.py` (new; one job: the drawing: `Board`, `bar`, as the mock's), `recipes/build_stack.py`
  (`download`, `fetch`, the base step), tests (a local HTTP server as `test_downloads_try_mirrors…` uses; the drawn
  frames captured with a fake terminal).
- Check: `python -m pytest -q tests/runner/test_stack_build.py -k download tests/runner/test_progress.py`
- Log: 2026-12-13 done. `recipes/progress.py` (`Board`, `Downloads`, `bar`, `base_phase`); `download()` reads in
  64 kB chunks and tells its watcher; `fetch()` settles a line per file. The base's bar is from the lock file and
  `conda-meta/`, not pixi's output (Implementation_Notes). The live doc split: `live-installer` holds the installer
  (live-recipes had passed the page cap). 7 progress tests, one fetch test; docs pass but rt2yd's.

## P5.5 · Build progress (S)

- Acceptance:
  - `Progress` (`build_stack.py:999`) draws, on a terminal: `name release  stage` (unpack, `patch <file>` each, configure,
    compile, install, check) with objects done of all when the log's last lines show make's or ninja's `[k/n]` or
    CMake's `[ p%]` (`PERCENT`), and under it `[i/n]`, a bar weighted by `minutes`, elapsed, time left, the log's path.
    The three-line log window stays, under them.
  - A finished package settles as `✓ name release  time  checks ok  patched: …`.
  - A package's real time is written into its stamp beside the digest (a second line, `minutes=<n>`), and is the next
    estimate when the recipe has no `minutes`; the digest reader takes the first line only.
- Files: `recipes/progress.py`, `recipes/build_stack.py` (`Progress`, `build()`, the stamp), tests.
- Check: `python -m pytest -q tests/runner/test_progress.py tests/runner/test_stack_build.py -k "stamp or progress"`
- Log: 2026-12-13 done. `stage()` names a command; `progress.Run` weighs the whole (an unknown estimate as the known
  ones' mean; time left only when every one is known); `compiled()` counts from the log. No real build ran (none is
  allowed in this round): the drawing is tested by its parts. 22 passed (progress, stamp, stage).

## P5.6 · One way in (S)

- Acceptance: `heimdall u-env stack build` runs `install.py` (with its words; `--yes` when given packages or settings
  on the line, so scripted calls never ask) on every platform (`cli.py:405-415`: the Mac branch gone); `bifrost -b`
  keeps calling the engine (it names its tools: no questions). The Slurm build job (`site.py:122-131`) runs
  `install.py --yes`. The help text (`cli.py:253-259`) names `./install.sh`.
- Files: `framework/runner/cli.py`, `framework/runner/site.py`, their tests (`grep -ln "build.sh\|bootstrap" tests/runner`).
- Check: `python -m pytest -q tests/runner/test_cli.py tests/runner/test_site.py -k "stack or build" -m 'not slow'`
- Log: 2026-12-13 done, with P5.1's deletions: `bootstrap.sh`, `platforms/mac/build.sh`, `test_bootstrap.py`.
  `cli.cmd_stack`'s build runs `install.py` (`--yes` when the line holds words); its no-build modes go to the engine.
  `install.py` takes a scripted call (`--yes packages=…`: no saved answers needed, none written; `--dry-run`: the
  saved answers, nothing written) and passes the engine's flags on. The build job runs `install.py --yes`. Stable pages
  naming the deleted files corrected (fresh-machine, stack, cluster, platforms). 289 passed (site, cli, complete,
  doctor, install, stack, image, roots, setup, bifrost, recipes, progress).

## P5.7 · A scripted session (XS)

- Acceptance: the mock's scripted sessions, rerun against the real installer with `machine=forge/scratch/round58/root`
  and `d` at the end: the dry run printed, `machine.toml` written there with `[install]`; `--saved`'s path: a rerun asks
  nothing. Under `script -qec` (a terminal) and through a pipe.
- Check: the two commands, recorded in this log with their outputs' last 30 lines.
- Log: done 2026-12-13. Both runs exit 0, from the checkout, `$R` = `forge/scratch/round58/Himinbjorg`, `$H` the
  checkout (substituted below; the scripts are long absolute paths).
  - Under a terminal: `printf '\n\na\n\nn\n\n0\n0\n\nd\n' | script -qec "python3 recipes/install.py
    machine=$PWD/forge/scratch/round58/root" /dev/null`: the three questions asked (Himinbjorg's parent taken from
    `machine=`'s, downloads default, toolkit `a` → @primary, ready-made `n`, cores 0, root_cores 0, graphics ON), the 4/4
    summary (22 packages, each at its proven release), `d`, then `saved in $R/machine.toml` and the dry run.
    454 lines. `machine.toml` was written from the template, with `[install] toolkit = "primary"`, `tools = []`,
    `from = "source"` in that order.
  - Through a pipe: `python3 recipes/install.py machine=$R --dry-run < /dev/null`: nothing asked (`saved answers in
    $R/machine.toml [install]: nothing asked (--ask asks again)`), the summary, `(the saved answers are left as they
    are)`, the dry run. 363 lines on stdout.
  - Found and fixed by the run: `set_value` put a new key under the table's header, so three keys saved in turn came
    out reversed; it now puts it after the table's last line. The summary said `0.0 h` when no recipe gives `minutes`;
    it now says `time not known` (no recipe gives `gb` or `minutes` yet).
  - Terminal run, last 30 lines:

    ```
    tar xf $R/forge/downloads/madgraph-3.8.1.tar.gz -C $R/stack/madgraph --strip-components=1
    cd $R/stack/madgraph && $R/base/.pixi/envs/default/bin/python $H/recipes/madgraph.py configure $R/stack/madgraph automatic_html_opening=False lhapdf_py3=$R/stack/LHAPDF/bin/lhapdf-config fastjet=$R/stack/fastjet/bin/fastjet-config pythia8_path=$R/stack/pythia8 hepmc_path=$R/stack/hepmc2 delphes_path=$R/stack/delphes/bin rivet_path=$R/stack/rivet yoda_path=$R/stack/yoda madanalysis5_path=$R/stack/madanalysis5
    cd $R/stack/madgraph && $R/base/.pixi/envs/default/bin/python $H/recipes/madgraph.py loop-tools $R/stack/madgraph $R/stack/qcdloop
    cd $R/stack/madgraph && $R/base/.pixi/envs/default/bin/python $H/recipes/madgraph.py noplugin $R/stack/madgraph/Template/NLO/MCatNLO
    ==> [20/22] whizard 3.1.8
    
    # == whizard 3.1.8
    rm -rf $R/forge/src/whizard
    mkdir -p $R/forge/src/whizard
    tar xf $R/forge/downloads/whizard-3.1.8.tar.gz -C $R/forge/src/whizard --strip-components=1
    cd $R/forge/src/whizard && CPATH=$R/stack/LHAPDF/include LIBS='-L$R/stack/LHAPDF/lib -Wl,-rpath,$R/stack/LHAPDF/lib -lLHAPDF' GPROF='' ./configure --prefix=$R/stack/whizard --enable-lhapdf --enable-hepmc --with-hepmc=$R/stack/hepmc3 --enable-fastjet --with-fastjet=$R/stack/fastjet --enable-pythia8 --with-pythia8=$R/stack/pythia8 --disable-dependency-tracking FC=gfortran
    cd $R/forge/src/whizard && CPATH=$R/stack/LHAPDF/include LIBS='-L$R/stack/LHAPDF/lib -Wl,-rpath,$R/stack/LHAPDF/lib -lLHAPDF' GPROF='' make -j5
    cd $R/forge/src/whizard && CPATH=$R/stack/LHAPDF/include LIBS='-L$R/stack/LHAPDF/lib -Wl,-rpath,$R/stack/LHAPDF/lib -lLHAPDF' GPROF='' make install
    ==> [21/22] onnxruntime 1.29.0
    
    # == onnxruntime 1.29.0
    rm -rf $R/stack/onnxruntime
    mkdir -p $R/stack/onnxruntime
    tar xf $R/forge/downloads/onnxruntime-1.29.0.tgz -C $R/stack/onnxruntime --strip-components=1
    ==> [22/22] geant4 11.4.2
    
    # == geant4 11.4.2
    rm -rf $R/forge/src/geant4
    mkdir -p $R/forge/src/geant4
    rm -rf $R/forge/build/geant4
    tar xf $R/forge/downloads/geant4-11.4.2.tar.gz -C $R/forge/src/geant4 --strip-components=1
    cmake -S $R/forge/src/geant4 -B $R/forge/build/geant4 -DCMAKE_INSTALL_PREFIX=$R/stack/geant4 -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_STANDARD=17 -DGEANT4_BUILD_MULTITHREADED=ON -DGEANT4_INSTALL_DATA=ON -DGEANT4_USE_GDML=ON -DGEANT4_USE_OPENGL_X11=ON -DGEANT4_USE_SYSTEM_CLHEP=OFF -DGEANT4_USE_SYSTEM_EXPAT=OFF -DGEANT4_USE_SYSTEM_ZLIB=OFF -DGEANT4_INSTALL_DATA_TIMEOUT=1500
    cmake --build $R/forge/build/geant4 -j5
    cmake --install $R/forge/build/geant4
    ==> done: source $H/gjallarhorn.sh (or gjallarhorn, in a new shell)
    ```

  - Pipe run, last 30 lines:

    ```
    
    # == madgraph 3.8.1
    rm -rf $R/stack/madgraph
    mkdir -p $R/stack/madgraph
    tar xf $R/forge/downloads/madgraph-3.8.1.tar.gz -C $R/stack/madgraph --strip-components=1
    cd $R/stack/madgraph && $R/base/.pixi/envs/default/bin/python $H/recipes/madgraph.py configure $R/stack/madgraph automatic_html_opening=False lhapdf_py3=$R/stack/LHAPDF/bin/lhapdf-config fastjet=$R/stack/fastjet/bin/fastjet-config pythia8_path=$R/stack/pythia8 hepmc_path=$R/stack/hepmc2 delphes_path=$R/stack/delphes/bin rivet_path=$R/stack/rivet yoda_path=$R/stack/yoda madanalysis5_path=$R/stack/madanalysis5
    cd $R/stack/madgraph && $R/base/.pixi/envs/default/bin/python $H/recipes/madgraph.py loop-tools $R/stack/madgraph $R/stack/qcdloop
    cd $R/stack/madgraph && $R/base/.pixi/envs/default/bin/python $H/recipes/madgraph.py noplugin $R/stack/madgraph/Template/NLO/MCatNLO
    
    # == whizard 3.1.8
    rm -rf $R/forge/src/whizard
    mkdir -p $R/forge/src/whizard
    tar xf $R/forge/downloads/whizard-3.1.8.tar.gz -C $R/forge/src/whizard --strip-components=1
    cd $R/forge/src/whizard && CPATH=$R/stack/LHAPDF/include LIBS='-L$R/stack/LHAPDF/lib -Wl,-rpath,$R/stack/LHAPDF/lib -lLHAPDF' GPROF='' ./configure --prefix=$R/stack/whizard --enable-lhapdf --enable-hepmc --with-hepmc=$R/stack/hepmc3 --enable-fastjet --with-fastjet=$R/stack/fastjet --enable-pythia8 --with-pythia8=$R/stack/pythia8 --disable-dependency-tracking FC=gfortran
    cd $R/forge/src/whizard && CPATH=$R/stack/LHAPDF/include LIBS='-L$R/stack/LHAPDF/lib -Wl,-rpath,$R/stack/LHAPDF/lib -lLHAPDF' GPROF='' make -j5
    cd $R/forge/src/whizard && CPATH=$R/stack/LHAPDF/include LIBS='-L$R/stack/LHAPDF/lib -Wl,-rpath,$R/stack/LHAPDF/lib -lLHAPDF' GPROF='' make install
    
    # == onnxruntime 1.29.0
    rm -rf $R/stack/onnxruntime
    mkdir -p $R/stack/onnxruntime
    tar xf $R/forge/downloads/onnxruntime-1.29.0.tgz -C $R/stack/onnxruntime --strip-components=1
    
    # == geant4 11.4.2
    rm -rf $R/forge/src/geant4
    mkdir -p $R/forge/src/geant4
    rm -rf $R/forge/build/geant4
    tar xf $R/forge/downloads/geant4-11.4.2.tar.gz -C $R/forge/src/geant4 --strip-components=1
    cmake -S $R/forge/src/geant4 -B $R/forge/build/geant4 -DCMAKE_INSTALL_PREFIX=$R/stack/geant4 -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_STANDARD=17 -DGEANT4_BUILD_MULTITHREADED=ON -DGEANT4_INSTALL_DATA=ON -DGEANT4_USE_GDML=ON -DGEANT4_USE_OPENGL_X11=ON -DGEANT4_USE_SYSTEM_CLHEP=OFF -DGEANT4_USE_SYSTEM_EXPAT=OFF -DGEANT4_USE_SYSTEM_ZLIB=OFF -DGEANT4_INSTALL_DATA_TIMEOUT=1500
    cmake --build $R/forge/build/geant4 -j5
    cmake --install $R/forge/build/geant4
    ```
