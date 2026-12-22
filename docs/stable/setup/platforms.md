---
id: platforms
summary: what differs on Ubuntu and on macOS; what is proven and what is not
code: install.sh, recipes/config/platforms.toml, recipes/config/base.toml
---

# Platforms

## Ubuntu

The primary target: every recipe was proven on 24.04. A newer Ubuntu brings a newer GCC, glibc and Python; the suspects, in build order, are ROOT against the new Python, ThePEG and Herwig (C++ headers no longer included transitively), Whizard's OCaml, Sherpa. The way out is usually a newer release (`<package>.release=…`), which moves versions. Byte-identical gates may fail on a new compiler: that is a decision, not a fault.

## macOS

**The stack has been built on an arm64 Mac on the conda base in part,** not end to end: which packages, at which releases, and each fix the build needed are in [build-fixes-mac](build-fixes-mac.md). That Mac pins the newer releases in its `machine.toml`; the older defaults are checked there only by their patches applying. Expect failures to judge. `build_stack.py` lays `recipes/config/platforms.toml`'s `[mac]` and each recipe's `os = "mac"` blocks by itself; `--platform mac` shows them anywhere.

1. **A native terminal.** On Apple Silicon, `uname -m` must print `arm64`: `./install.sh` refuses Rosetta.
2. **Xcode's command-line tools:** `xcode-select --install`, about 1 GB.
3. **Apple Silicon:** the conda base has pixi for it only; an Intel Mac has no base. Homebrew is not needed (`launch.sh` takes its bash when there is no base yet); its own HEP formulae (`root`, `hepmc3`, `lhapdf`, `pythia`, `yoda`, `rivet`, `fastjet`) must not be installed.
4. **Optional pdflatex:** BasicTeX, about 100 MB.
5. **Disk and time:** about 20 GB, and hours. Keep it plugged in.

```bash
./install.sh                                    # the questions; d prints the build, b builds
caffeinate -i ./install.sh --yes                # the saved answers: the base, then the stack
```

`launch.sh` opens a bash with the environment; macOS's own bash is 3.2. `machine.sh`, from `platforms.toml`'s `[mac.settings]` `setup_extra`, adds `DYLD_LIBRARY_PATH` (GNU `sed`, coreutils and bash are the base's). macOS drops `DYLD_LIBRARY_PATH` whenever one of its own programs starts, so the stack relies on absolute install names and rpaths. The watch socket is a file in `$TMPDIR/heimdall-watch/`. Some integration tests use `/proc`, and must skip with that reason.
