---
id: build-fixes-mac
summary: why the recipes build as they do on a Mac: each problem the arm64 build on the conda base hit, and what is done
code: recipes/packages, recipes/config/platforms.toml, recipes/config/base.toml, recipes/madgraph.py
---

# Build fixes: the Mac

Each was hit building the stack on an arm64 Mac on the conda base (conda-forge's Clang 23 with its libc++, `ld64`, `cctools`). The fixes are the recipes' own `[[when]] os = "mac"` blocks, each with a one-line `why`, and `recipes/config/platforms.toml` for what is no recipe's. A patch named below is in `recipes/packages/<name>/`. The other pages: [build-fixes](build-fixes.md), [build-fixes-generators](build-fixes-generators.md). Recipe keys: [recipe-format](recipe-format.md).

Most of these come from the toolchain, not the release: libc++ 23 no longer includes headers through others, and conda-forge's Python on the Mac is static. So each patch is applied to every release the Mac builds, and remade where a release's code differs.

| Package | Problem | What is done |
|---|---|---|
| LHAPDF | `import lhapdf` segfaults: its `build.py.in` links `libpython3.12.dylib` into the module, and conda-forge's Mac Python embeds Python statically, so a second runtime loads | `lhapdf-6.5.6-mac-python.patch`: on Darwin no `libpython` and no `stdc++` link; `-bundle -undefined dynamic_lookup`, as `sysconfig` says |
| HepMC3 | `std::back_inserter` without `<iterator>` in `HEPEVT_Helpers.h` (an installed header) and `Relatives.cc`; its CMake config gives no run path | `hepmc3-3.3.1-iterator.patch`; `-DCMAKE_INSTALL_NAME_DIR={install}/lib` |
| FastJet | `back_inserter` without `<iterator>` in `CompositeJetStructure.cc` and `Recluster.cc` | `fastjet-3.5.3-iterator.patch`, after the SISCone patch every platform takes |
| the base | conda-forge's GNU `binutils` overwrites `cctools`' `ar` and `ranlib`; the archives it writes (SVR4) are refused by `ld64`, so a static library's symbols go missing (FastJet's plugins) | `binutils` is Linux's only; the Mac's base takes `cctools` |
| the base | conda-forge's `libuuid` shadows the SDK's `<uuid/uuid.h>` (the base's `include/` comes first), which lacks Darwin's `uuid_string_t`: ROOT's `LockFileManager.cpp` fails | `libuuid` is Linux's only; the Mac takes `libSystem`'s |
| the base | `libgl-devel` and the other OpenGL development packages exist for Linux only | Linux's only; the Mac uses the SDK's `OpenGL.framework` |
| ROOT | bundled LLVM's `CrashRecoveryContext.cpp` uses `PRIO_DARWIN_*` without `<sys/resource.h>` | `root-mac-llvm-headers.patch`, every release |
| ROOT | `rmain.cxx` calls `std::getenv` and `exit` without `<cstdlib>`; from 6.42 bundled LLVM's `ProgramStack.cpp` (Apple Silicon's split stacks) calls `malloc` and `free` without it | `root-6.42.00-mac-cstdlib.patch` from 6.42; `root-6.40.04-mac-cstdlib.patch` before (only `rmain.cxx`, remade for that file) |
| ROOT | `rootcling_stage1` segfaults building Clang's C++ modules: ROOT's `std` module map wraps libc++ 23's, which splits out a module that imports `Darwin`, a cycle; and the base's `ncurses` headers shadow the SDK's inside `Darwin` | `-Druntime_cxxmodules=OFF`: the precompiled-header path |
| ROOT | the `x11` graphics are Linux's | `-Dcocoa=ON`, with `opengl`, `webgui`, `asimage` on (CMake takes the last of a repeated option) |
| all C++ | libc++ 23 keeps the old transitive includes only when `_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23` is defined: much C++17 code relies on them | `platforms.toml`: under `compiler = "clang >=23"`, defined in `CPPFLAGS` (autotools, and a build that overrides `CXXFLAGS`) and `CXXFLAGS` (CMake) |
| YODA, Rivet | `import yoda` segfaults (a second Python, as LHAPDF's); `make install` leaves the installed `core.so` pointing at `libYODA.dylib` in `forge/src/` | `yoda-2.1.5-mac-python.patch`, `rivet-4.1.5-mac-python.patch`: no `libpython` link, and `install_name_tool -change` on the installed module. Applied to the older releases too |
| MadAnalysis 5 | `HEPData.cpp` calls `std::lower_bound` without `<algorithm>`, and its Makefile writer sets its own `CXXFLAGS`, so the libc++ define never reaches it | `madanalysis5-1.11.3-algorithm.patch`. A patch for a `kind = "unpack"` recipe applies in its install folder |
| QCDLoop | its `config.sub` and `config.guess` (2009) refuse `arm64-apple-darwin` | `qcdloop-1.9.0-mac-arm64.patch` (arm64 only) |
| QCDLoop, Whizard, MadGraph | conda's `gfortran` and `clang++` on the Mac have only their target's names (`arm64-apple-darwin20.0.0-gfortran`): no bare `gfortran` | `FC={fc}` (and `F77`); MadGraph configured with `fortran_compiler={fc} cpp_compiler={cxx}`; `madgraph.py loop-tools` passes them, and `-lc++`, to its loop libraries |
| Whizard | its configure copies `clang++`'s link line into `CXXLIBS`, with a bare `-lto_library` | `CXXLIBS=-lc++` |
| MadGraph | its loop installers' Ninja calls `std::terminate()` without `<exception>` and drops the build's `CPPFLAGS`; on Darwin they run `sed -i ''`, which GNU `sed` (the base's) refuses, so OneLOop and COLLIER are silently skipped | `heptools-installers.patch` (`madgraph.py loop-tools`): `sed -i.bak`, `CPPFLAGS` kept, `<exception>` added |
| the shell | macOS ignores `LD_LIBRARY_PATH` | `platforms.toml`'s `setup_extra`: the libraries on `DYLD_LIBRARY_PATH` too, in Himinbjorg's `machine.sh` |
| PDF sets | a download that returns a few bytes of an error page, not an archive | no recipe change: a rerun fetches it |

## What is proven

Built on an arm64 Mac, each passing its checks, at the releases that Mac pins (`machine.toml`): LHAPDF 6.5.6, HepMC3 3.3.1, FastJet 3.5.3, YODA 2.1.5, MadAnalysis 5 1.11.3, QCDLoop 1.9.0. ROOT 6.42.00 compiled past each fix above in turn, and `rmain.cxx` compiles with the libc++ define, but its whole build has not finished. Rivet's patch, Whizard's and MadGraph's settings are checked only in dry runs; MadGraph's loop libraries built one by one with the installers' fixes. Each patch applies (`patch --dry-run`) to every release it is chosen for, the older defaults included, which no Mac has built.
