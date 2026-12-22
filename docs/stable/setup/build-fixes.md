---
id: build-fixes
summary: why the core recipes are written as they are: each problem a build hit and what is done about it
code: recipes/packages, recipes/config/base.toml, recipes/helpers/h5cc_plain.py
---

# Build fixes: the core

Each was hit on a real build, and the recipes do what the right column says. Before changing a recipe, read its row. The generators: [build-fixes-generators](build-fixes-generators.md).

| Package | Problem | What is done |
|---|---|---|
| all | ROOT, Rivet, Pythia8 and the module programs pass C++ types across libraries: mixed standards are ABI trouble | one standard for everything, `cxx_std` (17; 20 with a ready-made ROOT): `-std=c++{cxx_std}` in every build's `CXXFLAGS` (`{cxxflags}`), `CMAKE_CXX_STANDARD`, and `rules.mk`'s from `stack/.stamps/cxx_std` |
| all | the build of one package needs the ones before it on its paths | the base's (or venv's) `bin/` first on `PATH`, and every install on `PATH`, `LD_LIBRARY_PATH` and `PYTHONPATH`, as `gjallarhorn.sh` gives them later (`settings.toml [env]` for the rest) |
| all, on the base | conda's GCC searches its own sysroot, not `/usr`; a program built on the base needs the base's `libstdc++` at run time | every build inside the base's activation, `-isystem <base>/include` and `-Wl,-rpath,<base>/lib` (`{cflags}`, `{cxxflags}`, `{ldflags}`); `<base>/lib` never on `LD_LIBRARY_PATH` |
| YODA, Rivet, Pythia8, ThePEG, Herwig | on the base, their configure looks for zlib in `/usr/local /usr` (adding `-I/usr/include`: the OS's glibc headers among the base's, "bits/timesize.h: No such file") and for GSL on "the system" | `--with-zlib=<base>` (Pythia8: `--with-gzip=<base>`), `--with-gsl=<base>`, each recipe's own |
| the base | conda-forge's ROOT is built against glibc 2.17's headers and pins that sysroot; the compilers alone get 2.28 | the sysroot unpinned in `base.toml`: the newest the solve allows |
| the base | conda-forge's toml++ (header-only) ships a CMake config and no pkg-config file, which `env/stack.toml`'s probe asks for: App_Pythia and the module kit do not build | `base/pkgconfig/tomlplusplus.pc`, written for the installed version (`[base.pkgconfig]`), on `PKG_CONFIG_PATH` by `activate.sh` |
| ready-made ROOT | conda-forge builds it for C++20 and 23 only; at the stack's C++17, every source including it warns that the standards differ | a ready-made ROOT makes the stack C++20, and the base asks for that build (`conda_std`; `root_base * cxx20*`); a C++17 `cxx_std` set with it is refused |
| ready-made Pythia8 | its `pythia8-config --cxxflags` says `-std=c++11`, after the stack's own on the compile line | `framework/make/rules.mk` puts the stack's `-std` last |
| ready-made ROOT | its headers are in the base's `include/`, which every source sees, so `Module.hh` turns its ROOT output on in modules that do not link ROOT (`TVersionCheck` undefined) | `rules.mk`: a source using the kit links ROOT too when ROOT's headers are in the base |
| HepMC3 | `pyHepMC3` built but not installed; `GenEvent` missing from it | `-DHEPMC3_Python_SITEARCH<XY>=<venv site-packages>` (`HEPMC3_PYTHON_INSTALL_DIR` is ignored), and `-fno-lto`: LTO strips the pybind11 symbols |
| FastJet | several Rivets in one process (InprocJets, `rivet_threads`) cluster SISCone jets with one shared random state: other jets, or a FastJet internal error | each release's own patch, `recipes/packages/fastjet/fastjet-<release>-siscone-thread-local-ranlux.patch` (`fastjet.patch=""` builds without it), the state per thread; one thread draws exactly what it drew before |
| fjcontrib | `make install` gives only static contrib libraries | `make fragile-shared-install` as well: `libfastjetcontribfragile.so`, as the lab PC has it |
| ROOT | 6.40.00's `rootcling_stage1` failed to link (`clang::CodeGenerator::GetModule()`) | a reason never to take a release unseen |
| ROOT | since 6.42 it no longer falls back to its builtins for pcre2, civetweb, vdt, GSL and CFITSIO (`fitsio` is on by default: a site's first configure stopped at `The required package CFITSIO was not found`) | pcre2, vdt, GSL and cfitsio in the base's `root` libraries; `-Dbuiltin_civetweb=ON -Dbuiltin_vdt=ON`, fetched from SPI during the build |
| ROOT | its builtin xrootd is configured with none of ROOT's settings, and on a site's nodes found `/usr/include/systemd`, which the base's compiler does not see | told not to look for systemd (its `pre`, which fails the build when a release no longer has the line): ROOT uses xrootd's client only |
| CMake | on a RHEL-like OS a package installs into `lib64/`, where what needs it does not look (Rivet's checks found no `libHepMC3.so.4`; Pythia's configure no HepMC3) | every CMake build gets `-DCMAKE_INSTALL_LIBDIR=lib`, and the build's library path holds each install's `lib64/` beside `lib/`; in no digest, so a stack built where CMake chose `lib/` is unchanged |
| ROOT | parallel compilation of its LLVM/Cling OOM-kills `cc1plus`, and the truncated objects then fail later links with errors that look unrelated | `root_cores`: one compiler per 1.3 GB of available memory (12 on an idle 16 GB); every other package at `cores` |
| ROOT | `-DPYTHON_EXECUTABLE`, `-Dglew`, `-Dpython3` are ignored since 6.40 | `-DPython3_EXECUTABLE=<venv>` (FindPython3), `-Dpyroot=ON` |
| ROOT | an external xrootd 6.x is untested against ROOT 6.40 and later, and ROOT does not read `XROOTD_ROOT_DIR` | `-Dxrootd=ON -Dbuiltin_xrootd=ON`, `-Ddavix=OFF` |
| ROOT | the features the framework and the lab PC use | `mathmore roofit tmva fftw3 sqlite xml gdml http imt ssl vdt` on; `x11 opengl webgui asimage` follow `graphics` |
| Pythia8 | its Rivet and ROOT plugins exist only if it is built after them | after ROOT and Rivet; `optional` adds `--with-root --with-rivet` when they are there |
| Pythia8 | its check reads `CT14lo`, which on a fresh Himinbjorg came after it | `pdfsets` among its `needs` |
| LHAPDF | `lhapdf install` puts the sets in LHAPDF's own data folder; `--with-pdfsets-path` is no option of 6.5.6's configure (autoconf ignores it) | `--datadir={install}/data`, and `exports` tells the shell `LHAPDF_DATA_PATH` |
| HDF5, YODA | YODA's configure takes the HDF5 type from `h5cc`'s name (`*h5cc`: serial; else HDF5 off while the headers still include it, and the build fails), and HDF5 2.x's `h5cc` broke its link line | `plain-h5cc`, a one-line `h5cc` (`recipes/helpers/h5cc_plain.py`); YODA takes HDF5 only from the stack's (`--disable-h5` unless `optional` finds it): a system's broke its link |
| the base, ROOT | on the base ROOT turned `xml` off (conda-forge split libxml2's headers into `libxml2-devel`), refused `opengl` without `gl2ps`, and took `nlohmann_json` and OpenGL from `/usr` until CMake was kept out of it | those in `base.toml`'s `[base.libraries] root`; OpenGL's development packages are Linux's (the Mac: [build-fixes-mac](build-fixes-mac.md)) |
| Python | pip wheels of FastJet or HepMC3 do not match the stack's symbols | every compiled HEP library is built here; pip installs only pure-Python and ML packages |
