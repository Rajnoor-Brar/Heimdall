# macOS stack build fixes · ripe to clear

Installation command: `bash recipes/platforms/mac/build.sh packages=@primary`

## Environment context

- **Host / target:** macOS arm64 (`aarch64-apple-darwin20.0.0`)
- **Base (`base = "conda"`):** conda-forge workspace created by `pixi 0.85.0` at `/Users/Rajnoor/Himinbjorg/base` (227 packages after removing `binutils`/`binutils_impl_osx-arm64`; Python `3.12.16`)
- **Toolchain:** conda-forge `Clang 23.1.6` (`arm64-apple-darwin20.0.0-clang++` / `arm64-apple-darwin20.0.0-clang`) with `libc++`, `ld64-956.6`, `cctools 1030.6.3`, `CMake 4.5.1`
- **Build flags:** `C++17`, `-O2`, `-isystem/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/include`, `-Wl,-rpath,/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/lib`

---

## 1. `lhapdf` 6.5.6: `import lhapdf` segfaults (`exit -11`)

### Error

```
==> lhapdf 6.5.6: check version: ok
==> lhapdf 6.5.6: check python: import lhapdf: FAIL (exit -11)
```

Running `python -X faulthandler -c "import lhapdf"` segfaulted in `_call_with_frames_removed` / `create_module` while loading `stack/LHAPDF/lib/python3.12/site-packages/lhapdf/__init__.py`.

### Why

- Conda-forge's `osx-arm64` `python` binary (`/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/python`) embeds Python statically (`sysconfig` reports `Py_ENABLE_SHARED = 0`, `LDLIBRARY = 'libpython3.12.a'`, and `otool -L` on `python` lists only `/usr/lib/libSystem.B.dylib`).
- LHAPDF 6.5.6's `wrappers/python/build.py.in` searches `LIBPL` and `LIBDIR` for `libpython*.*`, falls back to `glob(LIBDIR/libpython*.*)`, and links `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/lib/libpython3.12.dylib` directly into `lhapdf.so` alongside `-lstdc++` and `-shared -fPIC` (`otool -L` on `lhapdf.so` showed `@rpath/libpython3.12.dylib`).
- Importing `lhapdf.so` via `dlopen` loaded `libpython3.12.dylib` as a second Python runtime in the static interpreter process, causing an immediate `SIGSEGV` during module initialization.
- On macOS, `clang++` also uses `libc++` rather than `libstdc++`, and Python extensions link with `-bundle -undefined dynamic_lookup` (matching `sysconfig.get_config_var("LDSHARED")`).

### Fix

- Added [lhapdf-6.5.6-mac-python.patch](../../recipes/patches/lhapdf-6.5.6-mac-python.patch) for `wrappers/python/build.py.in`: when `sys.platform == "darwin"`, skip the `libpython*.*` lookup/link, drop `"stdc++"` from `libraries`, and link with `-bundle -undefined dynamic_lookup -fPIC`.
- Added `[packages.lhapdf]` with `patch = "recipes/patches/lhapdf-6.5.6-mac-python.patch"` in [mac.toml](../../recipes/platforms/mac/mac.toml).
- Added dry-run patch assertion in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- `bash recipes/platforms/mac/build.sh packages=lhapdf`: `check version: ok`, `check python: import lhapdf: ok`.
- `otool -L /Users/Rajnoor/Himinbjorg/stack/LHAPDF/lib/python3.12/site-packages/lhapdf/lhapdf.so`: links `libLHAPDF.dylib`, `libSystem.B.dylib`, `CoreFoundation`, `@rpath/libc++.1.dylib`, and `libc++abi.dylib` (no `libpython3.12.dylib`).

---

## 2. `pdfsets`: download failure due to network issue (no code change)

### Error

```
==> pdfsets: check the sets: MISSING (MSHT20lo_as130 MSHT20qed_lo NNPDF40_lo_as_01180 NNPDF40MC_lo_as_01180_qed NNPDF40MC_nlo_as_01180_qed MSHT20nlo)
```

In `/Users/Rajnoor/Himinbjorg/forge/logs/pdfsets.log`: 22 PDF set downloads returned `142.0 B` and failed extraction (`Unable to extract ...tar.gz to /Users/Rajnoor/Himinbjorg/stack/LHAPDF/share/LHAPDF`).

### Why

- Transient network failure during download (142-byte non-archive responses).
- Only 6 names appeared in `MISSING (...)` because `recipes/verify.py` truncates the missing-items summary at 110 characters.

---

## 3. `hepmc3` 3.3.1: `no member named 'back_inserter' in namespace 'std'`

### Error

```
/Users/rajnoor/Himinbjorg/forge/src/hepmc3/search/src/Relatives.cc:125:56: error: no member named 'back_inserter' in namespace 'std'
/Users/rajnoor/Himinbjorg/forge/src/hepmc3/include/HepMC3/HEPEVT_Helpers.h:196:64: error: no member named 'back_inserter' in namespace 'std'
```
(Lines 125, 156 in `Relatives.cc`; lines 196, 206, 212, 345, 355, 361 in `HEPEVT_Helpers.h`.)

### Why

Newer `libc++` (Clang 23.1.6) removed transitive `#include <iterator>` from `<algorithm>`, `<map>`, and `<vector>`. Both files use `std::back_inserter` without `#include <iterator>`. `HEPEVT_Helpers.h` is also an installed public header used by downstream packages.

### Fix

- Added [hepmc3-3.3.1-iterator.patch](../../recipes/patches/hepmc3-3.3.1-iterator.patch) adding `#include <iterator>` to `include/HepMC3/HEPEVT_Helpers.h` and `search/src/Relatives.cc`.
- Added `patch = "recipes/patches/hepmc3-3.3.1-iterator.patch"` under `[packages.hepmc3]` in [mac.toml](../../recipes/platforms/mac/mac.toml) (leaving Linux recipe digests unchanged).
- Added dry-run patch assertion in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- `bash recipes/platforms/mac/build.sh packages=hepmc3`: `check version: ok`, `check search library: ok`, `check python: import pyHepMC3: ok`.

---

## 4. `fastjet` 3.5.3: `use of undeclared identifier 'back_inserter'`

### Error

```
CompositeJetStructure.cc:111:46: error: use of undeclared identifier 'back_inserter'
```

### Why

Same `libc++` transitive `<iterator>` removal: `src/CompositeJetStructure.cc` (line 111) and `tools/Recluster.cc` (line 241) call `back_inserter` (`using namespace std;`) without `#include <iterator>`. Because `recipes/toolkits/standard.toml` already sets `patch = "recipes/patches/fastjet-3.5.3-siscone-thread-local-ranlux.patch"` (a scalar string that a second `patch` would overwrite), the macOS fix cannot use `patch`.

### Fix

- Added [fastjet-3.5.3-iterator.patch](../../recipes/patches/fastjet-3.5.3-iterator.patch) adding `#include <iterator>` to `src/CompositeJetStructure.cc` and `tools/Recluster.cc`.
- Added `[packages.fastjet]` with `pre = ["patch -p0 -i {repo}/recipes/patches/fastjet-3.5.3-iterator.patch"]` in [mac.toml](../../recipes/platforms/mac/mac.toml), keeping `standard.toml`'s SISCone `patch` intact.
- Added dry-run assertion for both patches in [test_stack_build.py](../../tests/runner/test_stack_build.py).

---

## 5. `base` on `osx-arm64`: GNU `binutils` clobbered `cctools` `ar`/`ranlib`, breaking static archives (`fastjet`)

### Error

```
ld: warning: ignoring file ../plugins/SISCone/.libs/libSISConePlugin.a, building for macOS-arm64 but attempting to link with file built for unknown-unsupported file format ( 0x21 0x3C 0x61 0x72 0x63 0x68 0x3E 0x0A 0x2F 0x20 0x20 0x20 0x20 0x20 0x20 0x20 )
Undefined symbols for architecture arm64:
  "vtable for fastjet::SISConePlugin", referenced from:
      _main in 03_plugin-03-plugin.o
```
(And similarly `ignoring file .../libTrackJetPlugin.a ...` across all FastJet static plugin archives in `example/03-plugin` and `example/fastjet_timing_plugins`.)

### Why

- `recipes/base.toml` listed `"binutils"` in `[base.tools].build` for every platform.
- On `osx-arm64`, conda-forge's `binutils 2.44` (`binutils` + `binutils_impl_osx-arm64`) provides GNU Binutils and **clobbered** `cctools` (`bin/ar`, `bin/ranlib`) and `cctools_impl_osx-arm64` (`bin/arm64-apple-darwin20.0.0-ar`, `bin/arm64-apple-darwin20.0.0-ranlib`, `nm`, `strip`, `size`, `strings`, `c++filt`, recorded under `__clobbers__/` in their `conda-meta/*.json`).
- `activate_cctools_osx-arm64.sh` still exports `AR=arm64-apple-darwin20.0.0-ar` and `RANLIB=arm64-apple-darwin20.0.0-ranlib`, so `libtool` ran `GNU ar (GNU Binutils) 2.44` and wrote SVR4/GNU archives (`!<arch>\n/` + `//` long-name table) instead of Darwin BSD archives (`__.SYMDEF`).
- `arm64-apple-darwin20.0.0-ld` (`ld64-956.6`) rejects SVR4 archives, ignoring all plugin `.a` files and leaving symbols undefined.

### Fix

- Updated [base.toml](../../recipes/base.toml): moved `"binutils"` out of `[base.tools].build` into `[base.platform.linux-64].tools` and `[base.platform.linux-aarch64].tools`, and set `[base.platform.osx-arm64].tools = ["cctools", "sed", "coreutils", "bash"]`.
- Updated `test_the_base_gives_the_unprefixed_binutils` in [test_stack_build.py](../../tests/runner/test_stack_build.py) to assert `binutils` on Linux and `cctools` (with no `binutils`) on macOS.

### Verification

- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 3 passed (`89 deselected`).
- Confirmed `base/.pixi/envs/default/bin/{ar,ranlib,arm64-apple-darwin20.0.0-ar,arm64-apple-darwin20.0.0-ranlib}` were restored from `cctools` (`227` base packages).
- `bash recipes/platforms/mac/build.sh packages=fastjet`: `check version: ok`, `check plugins: ok`.

---

## 6. `root` 6.42.00: `PRIO_DARWIN_THREAD` / `PRIO_DARWIN_BG` undeclared in `CrashRecoveryContext.cpp`

### Error

```
/Users/rajnoor/Himinbjorg/forge/src/root/interpreter/llvm-project/llvm/lib/Support/CrashRecoveryContext.cpp:482:15: error: use of undeclared identifier 'PRIO_DARWIN_THREAD'
/Users/rajnoor/Himinbjorg/forge/src/root/interpreter/llvm-project/llvm/lib/Support/CrashRecoveryContext.cpp:482:38: error: use of undeclared identifier 'PRIO_DARWIN_BG'
/Users/rajnoor/Himinbjorg/forge/src/root/interpreter/llvm-project/llvm/lib/Support/CrashRecoveryContext.cpp:488:22: error: use of undeclared identifier 'PRIO_DARWIN_THREAD'
```

*(Note: an earlier ROOT attempt also failed at `BUILTIN_XROOTD` with `status_code: 60` when the campus captive portal returned a `CN=*.iitmandi.ac.in` TLS certificate for `lcgpackages.web.cern.ch` and `github.com`; once connected, `BUILTIN_XROOTD` and `BUILTIN_CIVETWEB` built cleanly. `xcrun: error: unable to find utility "ld-classic"` during LLVM configure is non-fatal.)*

### Why

`CrashRecoveryContext.cpp` calls `setpriority(PRIO_DARWIN_THREAD, 0, PRIO_DARWIN_BG)` and `getpriority(PRIO_DARWIN_THREAD, 0)` under `#ifdef __APPLE__` without `#include <sys/resource.h>`. Under conda-forge `Clang 23.1.6` + `libc++`, `<sys/resource.h>` is no longer included transitively (preprocessed output confirmed no `sys/resource.h` inclusion).

### Fix

- Added [root-6.42.00-mac-llvm-headers.patch](../../recipes/patches/root-6.42.00-mac-llvm-headers.patch) adding `#ifdef __APPLE__` / `#include <sys/resource.h>` / `#endif` to `interpreter/llvm-project/llvm/lib/Support/CrashRecoveryContext.cpp` (and `#include <cstdlib>` to `ProgramStack.cpp`, §8).
- Added `patch = "recipes/patches/root-6.42.00-mac-llvm-headers.patch"` under `[packages.root]` in [mac.toml](../../recipes/platforms/mac/mac.toml) (leaving `base.toml`'s `[packages.root].pre` intact and Linux unchanged).
- Added dry-run patch assertion in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- `bash recipes/platforms/mac/build.sh packages=root` passed `CrashRecoveryContext.cpp` and all preceding `LLVMSupport` targets before hitting `LockFileManager.cpp` below.

---

## 7. `base` on `osx-arm64`: conda-forge `libuuid` shadowed macOS SDK `<uuid/uuid.h>` (`root` `LockFileManager.cpp`)

### Error

```
/Users/rajnoor/Himinbjorg/forge/src/root/interpreter/llvm-project/llvm/lib/Support/LockFileManager.cpp:93:3: error: unknown type name 'uuid_string_t'
   93 |   uuid_string_t UUIDStr;
```

### Why

- `recipes/base.toml` included `"libuuid"` (`util-linux`) in `[base.libraries].root` for all platforms.
- Because the build passes `-isystem/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/include` before `-isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk`, `base/include/uuid/uuid.h` shadowed the macOS SDK's `/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/uuid/uuid.h`.
- On macOS, `<uuid/uuid.h>` and `uuid_*` come from `libSystem` (which defines Darwin's `uuid_string_t`); `util-linux`'s `uuid.h` lacks `uuid_string_t`. No conda package in `base` depends on `libuuid`, and `recipes/platforms/mac/Brewfile` does not install it.

### Fix

- Updated [base.toml](../../recipes/base.toml): moved `"libuuid"` out of `[base.libraries].root` into `[base.platform.linux-64].libraries` and `[base.platform.linux-aarch64].libraries`.
- Updated `test_the_base_gives_the_unprefixed_binutils` in [test_stack_build.py](../../tests/runner/test_stack_build.py) to assert `libuuid` on Linux and its absence on macOS.

### Verification

- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 3 passed (`89 deselected`).
- `bash recipes/platforms/mac/build.sh packages=@primary` passed `LockFileManager.cpp` before hitting `ProgramStack.cpp` below.

---

## 8. `root` 6.42.00: `malloc` / `free` undeclared in `ProgramStack.cpp`

### Error

```
/Users/rajnoor/Himinbjorg/forge/src/root/interpreter/llvm-project/llvm/lib/Support/ProgramStack.cpp:114:17: error: use of undeclared identifier 'malloc'
/Users/rajnoor/Himinbjorg/forge/src/root/interpreter/llvm-project/llvm/lib/Support/ProgramStack.cpp:119:3: error: use of undeclared identifier 'free'
```

### Why

`ProgramStack.h` defines `LLVM_HAS_SPLIT_STACKS` only on Apple Silicon (`__APPLE__ && __MACH__ && __aarch64__`). Under `LLVM_HAS_SPLIT_STACKS`, `ProgramStack.cpp` skips `#include "llvm/Support/thread.h"` and compiles `runOnNewStack` using `malloc` and `free` without `#include <cstdlib>`. Conda-forge `libc++` 23 no longer includes `<cstdlib>` transitively via the remaining headers.

### Fix

- Added `#include <cstdlib>` to `interpreter/llvm-project/llvm/lib/Support/ProgramStack.cpp` in [root-6.42.00-mac-llvm-headers.patch](../../recipes/patches/root-6.42.00-mac-llvm-headers.patch).

### Verification

- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 3 passed (`89 deselected`).
- `bash recipes/platforms/mac/build.sh packages=@primary` passed `ProgramStack.cpp`, all LLVM/Clang/Cling libraries, and `clad` (58%), before `rootcling_stage1` crashed generating `G__Core.cxx` below.

---

## 9. `root` 6.42.00: `rootcling_stage1` segfaults building Clang C++ modules (`std -> Darwin -> std` cycle + `ncurses` header shadowing)

### Error

```
While building module 'Core':
While building module 'std' imported from input_line_1:1:
While building module 'Darwin' imported from /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/langinfo.h:29:
In file included from <module-includes>:8:
/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/_modules/_darwin_c_errno.h:31:10: fatal error: cyclic dependency in module 'std': std -> Darwin -> std
#include <errno.h>
         ^
...
/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/langinfo.h:29:10: fatal error: could not build module 'Darwin'
#include <_langinfo.h>
 ~~~~~~~~^
#4 ... clang::Sema::PopDeclContext()
Segmentation fault
```

### Why

Two module-build conflicts under `libc++ 23` + `MacOSX27.0.sdk` + the conda base triggered the null `DeclContext` crash in `Sema::PopDeclContext()`:

1. **`std_darwin.modulemap` cycle:** `cmake/scripts/std_modulemap_darwin_fix.py` wraps the entire `base/include/c++/v1/module.modulemap` inside one `module std [system] { ... }`. In `libc++ 23`, `module.modulemap` explicitly splits out `module std_config`, `module std_core` (containing `<__math/abs.h>`), and top-level C compatibility modules (`module std_errno_h`, `module std_math_h`, `module std_string_h`, etc.) so they don't cycle with system headers; wrapping them inside `module std` creates `std -> Darwin -> std` and `std -> std_math_h -> std` cycles.
2. **Conda `ncurses` shadowing inside module `Darwin`:** `RootMacros.cmake` forwards `-I/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/include` after `-compilerI /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include`, and Clang searches `-I` ahead of `-compilerI` (`-isystem`). When `std_core` and `std_*_h` were left top-level, building `Darwin.pcm` (`curses.h` / `form.h`) picked up conda-forge's `base/include/unctrl.h` and `base/include/ncursesw/curses.h` (`conflicting types for 'unctrl'`, `'keyname'`, `'mvscanw'`, `'mvwscanw'`, `'newterm'`, `'scanw'`).

### Fix

- Added `"-Druntime_cxxmodules=OFF"` to `[packages.root].extra` in [mac.toml](../../recipes/platforms/mac/mac.toml), switching macOS ROOT to its non-modular PCH path (`etc/allDict.cxx.pch` and per-library `*_rdict.pcm`) instead of Clang C++ modules (`std.pcm` / `Darwin.pcm`). `grep` across `src/`, `framework/`, `recipes/`, and `tests/` confirms nothing in Heimdall relies on `runtime_cxxmodules`.
- Added dry-run assertion for `"-Druntime_cxxmodules=OFF"` in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- Direct `rootcling_stage1` reproduction without `-cxxmodule` (the `runtime_cxxmodules=OFF` path) exited `0` and generated `G__Core.cxx` cleanly.
- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 3 passed (`89 deselected`).
- `bash recipes/platforms/mac/build.sh packages=@primary` passed `G__Core`, `libcpyrt.so`, and everything through 63% before hitting `main/src/rmain.cxx` below.

---

## 10. `root` 6.42.00 (`rmain.cxx`) & `libc++ 23` transitive includes (`_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23`)

### Error

```
/Users/rajnoor/Himinbjorg/forge/src/root/main/src/rmain.cxx:47:57: error: no member named 'getenv' in namespace 'std'
/Users/rajnoor/Himinbjorg/forge/src/root/main/src/rmain.cxx:70:7: error: use of undeclared identifier 'exit'; did you mean '_exit'?
```

### Why

- `main/src/rmain.cxx` includes `"TRint.h"`, `"RConfigure.h"`, `<cstdio>`, and `<unistd.h>`, and calls `std::getenv` and `exit` without `#include <cstdlib>`.
- Conda-forge's `libc++ 23` (`base/include/c++/v1/`) gates pre-LLVM-23 transitive includes (`<cstdlib>`, `<iterator>`, `<cstring>`, `<memory>`, etc. across `algorithm`, `map`, `iterator`, `chrono`, `ostream`, `locale`, etc.) behind `#if defined(_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23) && _LIBCPP_STD_VER <= 20`.

### Fix

- Added `-D_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23` to both `CPPFLAGS` and `CXXFLAGS` under `[env]` in [conda.toml](../../recipes/platforms/mac/conda.toml), protecting the remainder of ROOT and downstream `C++17` packages on `base = "conda"` without changing package recipe digests.
- Added `#include <cstdlib>` to `main/src/rmain.cxx` in [root-6.42.00-mac-llvm-headers.patch](../../recipes/patches/root-6.42.00-mac-llvm-headers.patch) (covers `base = "system"` too).
- Added dry-run assertion for `-D_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23` in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- Direct compile check of `main/src/rmain.cxx` with `-D_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23`: exited `0`.
- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 3 passed (`89 deselected`).
- `bash recipes/platforms/mac/build.sh --dry-run packages=@primary`: confirmed `CXXFLAGS` and `CPPFLAGS` export `-D_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23`.
- Full `bash recipes/platforms/mac/build.sh packages=@primary` build pending user run.

---

## 11. `yoda` 2.1.5 (and `rivet` 4.1.5): `import yoda` segfaults (`exit -11`) and installed `core.so` points to `forge/src/`

### Error

```
==> yoda 2.1.5: check version: ok
==> yoda 2.1.5: check python: write and read: FAIL (exit -11)
```

Running `python -X faulthandler -c "import yoda"` exited with `139` (`SIGSEGV`) importing `yoda.core` in `yoda/__init__.py` line 2. Both `lldb` and `/Users/Rajnoor/Library/Logs/DiagnosticReports/python3.12-2026-12-11-003631.ips` showed `EXC_BAD_ACCESS (code=1, address=0x38)` in `libsystem_pthread.dylib` (`pthread_mutex_lock + 20`) inside `libpython3.12.dylib` (`PyThread_acquire_lock_timed` ← `PyModuleDef_Init`).

### Why

1. **Duplicate Python runtime (`libpython3.12.dylib`):** `YODA-2.1.5/pyext/build.py.in` (exact same CEDAR template as `lhapdf`) links `core.so` and `util.so` with `-shared -fPIC` and explicitly links `base/lib/libpython3.12.dylib` (`otool -L` showed `@rpath/libpython3.12.dylib` in both). Because conda-forge `python` embeds `libpython` statically, `dlopen` loads a second uninitialized `libpython3.12.dylib` whose runtime mutex is `NULL`, crashing at `NULL + 0x38`.
2. **Stale forge build path in installed `core.so`:** In `YODA-2.1.5/pyext/Makefile.in`, `all-local` changes `core.so` to point to `$(abs_top_srcdir)/src/.libs/libYODA.dylib`, and `install-exec-local` runs `cp -r $(abs_builddir)/build/yoda $(DESTDIR)$(YODA_PYTHONPATH)/` **before** running `install_name_tool -change` on `$(abs_builddir)/build/yoda/core.so`. Consequently, `stack/yoda/lib/python3.12/site-packages/yoda/core.so` kept `/Users/rajnoor/Himinbjorg/forge/src/yoda/src/.libs/libYODA.dylib` instead of `/Users/Rajnoor/Himinbjorg/stack/yoda/lib/libYODA.dylib`.
3. **Same upstream bugs in `rivet 4.1.5`:** Inspecting `rivet-4.1.5.tar.gz` (`Rivet-4.1.5/pyext/build.py.in` and `Rivet-4.1.5/pyext/Makefile.in`) confirmed both identical defects (while `pythia8-8318.tgz` `plugins/python/Makefile` already uses `-Wl,-undefined,dynamic_lookup` without `libpython`).

### Fix

- Added [yoda-2.1.5-mac-python.patch](../../recipes/patches/yoda-2.1.5-mac-python.patch) and [rivet-4.1.5-mac-python.patch](../../recipes/patches/rivet-4.1.5-mac-python.patch):
  - In `pyext/build.py.in`: skip linking `libpython*.*` when `sys.platform == "darwin"` and link with `-bundle -undefined dynamic_lookup -fPIC`.
  - In `pyext/Makefile.in` (`install-exec-local`): target `$(DESTDIR)$(YODA_PYTHONPATH)/yoda/core.so` (or `$(DESTDIR)$(RIVET_PYTHONPATH)/rivet/core.so`) with `install_name_tool -change` after `cp -r` instead of the staging copy.
- Added `[packages.yoda]` and `[packages.rivet]` `patch` entries in [mac.toml](../../recipes/platforms/mac/mac.toml).
- Added dry-run assertions for both patches in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- `patch -p0 --dry-run` verified clean application on extracted `YODA-2.1.5` and `Rivet-4.1.5` `pyext/` files.
- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "rebuild or test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 6 passed (`87 deselected`).
- `bash recipes/platforms/mac/build.sh packages=yoda`: `check version: ok`, `check python: write and read: ok` (`done in 1min 51s`).
- `otool -L` on installed `stack/yoda/lib/python3.12/site-packages/yoda/{core.so,util.so}` confirmed both link `/Users/Rajnoor/Himinbjorg/stack/yoda/lib/libYODA.dylib` (no `forge/src/` path) and neither links `libpython3.12.dylib`.
- `rivet 4.1.5` dry-run patch wiring verified via `test_the_mac_on_the_conda_base_needs_no_homebrew`; full `@primary` build through `rivet` onward ready to resume.

---

## 12. `madanalysis5` 1.11.3: `std::lower_bound` undeclared in `SampleAnalyzer` `HEPData.cpp` (and `patch` directory for `unpack` recipes)

### Error

```
MA5:    Component 2/11 - library: SampleAnalyzer commons
Service/HEPData.cpp:85:18: error: no member named 'lower_bound' in namespace 'std'
   85 |   auto it = std::lower_bound(bin_edges_.begin(), bin_edges_.end(), x);
```
Log: `/Users/Rajnoor/Himinbjorg/stack/madanalysis5/tools/SampleAnalyzer/Commons/compilation.log`.

### Why

- `tools/SampleAnalyzer/Commons/Service/HEPData.cpp` calls `std::lower_bound` without `#include <algorithm>` (`HEPData.h` includes `<string>` and `<vector>`; `HEPData.cpp` includes `<cfloat>` and `<fstream>`), which fails under conda-forge `libc++ 23`.
- `conda.toml`'s `-D_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23` does not reach SampleAnalyzer because `madanalysis/build/makefile_writer.py` overwrites `CXXFLAGS` inside generated Makefiles (`CXXFLAGS  = -Wall -std=c++11 -O3 -fPIC -I$(MA5_BASE)/tools/`).
- Syntax-checking all 117 `.cpp` files across `SampleAnalyzer/{Commons,Interfaces/*,Process}`, all 31 `Process` files with exact `Process/Makefile` flags, and all 5 `Test/*` files confirmed `HEPData.cpp` was the only compile error.
- Additionally, `recipes/build_stack.py` unpacked `kind = "unpack"` recipes into `k["install"]` while `if p.get("patch"):` still ran `patch -d k["src"]`, which did not exist for `madanalysis5`.

### Fix

- Added [madanalysis5-1.11.3-algorithm.patch](../../recipes/patches/madanalysis5-1.11.3-algorithm.patch) adding `#include <algorithm>` to `tools/SampleAnalyzer/Commons/Service/HEPData.cpp`.
- Updated `build()` in [build_stack.py](../../recipes/build_stack.py) so `patch -d` uses `where` (`k["install"]` for `kind = "unpack"`, `k["src"]` otherwise), matching `pre`/`post`.
- Added `[packages.madanalysis5]` with `patch = "recipes/patches/madanalysis5-1.11.3-algorithm.patch"` in [mac.toml](../../recipes/platforms/mac/mac.toml).
- Added dry-run patch assertion (`-d {prefix}/stack/madanalysis5 -p0 ...`) in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "rebuild or test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 6 passed (`87 deselected`).
- `bash recipes/platforms/mac/build.sh packages=madanalysis5`: all 11/11 SampleAnalyzer components built and passed self-tests; `check installed: ok`, `check SampleAnalyzer compiled, and the version file MadGraph starts it by: ok` (`done in 33s`).

---

## 13. `qcdloop` 1.9.0 (and `gfortran` on `osx-arm64`): `config.sub` rejects `arm64-apple-darwin20.0.0`, and `FC=gfortran` misses `arm64-apple-darwin20.0.0-gfortran`

### Error

```
checking build system type... Invalid configuration `arm64-apple-darwin20.0.0': machine `arm64-apple' not recognized
configure: error: /bin/sh auxfiles/config.sub arm64-apple-darwin20.0.0 failed
```

### Why

1. **Outdated autotools scripts (`2009-11-20`):** Conda-forge's compiler activation sets `BUILD=arm64-apple-darwin20.0.0`, `build_alias=arm64-apple-darwin20.0.0`, and `host_alias=arm64-apple-darwin20.0.0`. `qcdloop1-1.9.0/auxfiles/config.sub` and `config.guess` predate Apple Silicon (`arm64-apple` / `aarch64`), so `config.sub` fails immediately.
2. **Prefixed `gfortran` on `osx-arm64`:** `recipes/base.toml` installs `gfortran_osx-arm64` (providing `arm64-apple-darwin20.0.0-gfortran` and exporting `FC` / `F77` in `activate.sh`, with no unprefixed `gfortran` in `base/bin/` because conda-forge's `gfortran` metapackage pulls in `gcc`). `standard.toml` hardcodes `FC=gfortran` / `F77=gfortran` on `qcdloop` and `whizard`, and `madgraph`'s `vendor/CutTools/makefile`, `vendor/IREGI/src/makefile_ML5_lib`, and `HEPToolInstaller.py` also default to `gfortran` (`HEPToolInstaller.py` also defaults `_cpp = 'g++'` and `_cpp_standard_lib = '-lstdc++'`). On a Mac with Homebrew this silently uses `/opt/homebrew/bin/gfortran`, and without Homebrew it fails.

### Fix

- Added [qcdloop-1.9.0-mac-arm64.patch](../../recipes/patches/qcdloop-1.9.0-mac-arm64.patch) updating `auxfiles/config.sub` (`aarch64` / `arm64-*` mapping to `aarch64-*`, yielding `aarch64-apple-darwin20.0.0`) and `auxfiles/config.guess` (`arm` → `aarch64` under `*:Darwin:*:*`).
- Added `[packages.qcdloop].patch` in [mac.toml](../../recipes/platforms/mac/mac.toml).
- Updated [conda.toml](../../recipes/platforms/mac/conda.toml):
  - `[packages.qcdloop].extra`: `["FC=arm64-apple-darwin20.0.0-gfortran", "F77=arm64-apple-darwin20.0.0-gfortran"]`
  - `[packages.whizard].extra`: `["FC=arm64-apple-darwin20.0.0-gfortran"]`
  - `[packages.madgraph].post`: configures `fortran_compiler=arm64-apple-darwin20.0.0-gfortran cpp_compiler=arm64-apple-darwin20.0.0-clang++`.
- Updated `loop_tools()` in [madgraph.py](../../recipes/madgraph.py) to pass `--fortran_compiler=$FC`, `--cpp_compiler=$CXX` (when set), `--cpp_standard_lib=-lc++` on `darwin`, and `FC=$FC` to `CutTools` and `IREGI` `make`.
- Updated `test_the_mac_on_the_conda_base_needs_no_homebrew` in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "rebuild or test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 6 passed (`87 deselected`).
- `bash recipes/platforms/mac/build.sh packages=qcdloop`: configured with `arm64-apple-darwin20.0.0-gfortran`, `check library: ok` (`done in 16s`); `otool -L stack/qcdloop/lib/libqcdloop1.dylib` links `@rpath/libgfortran.5.dylib` and `@rpath/libquadmath.0.dylib` (no Homebrew dependencies).
- `whizard` and `madgraph` overrides verified in dry-run via `test_the_mac_on_the_conda_base_needs_no_homebrew` (`madgraph` and `whizard` builds not yet run).

---

## 14. `madgraph` 3.8.1: Ninja `std::terminate()` without `<exception>` and GNU `sed` vs `sed -i ''` in `HEPToolsInstallers`

### Error

```
ninja.cc:124:7: error: no member named 'terminate' in namespace 'std'
  124 |       NINJA_THROW (invalid_argument("Rank is too high."));
./ninja/types.hh:26:39: note: expanded from macro 'NINJA_THROW'
   26 | # define NINJA_THROW(exception) (std::terminate())
```
Followed by `HEPToolInstaller.py ... ninja ... returned non-zero exit status 9` (`/Users/Rajnoor/Himinbjorg/forge/logs/madgraph.log`). Meanwhile `HEPTools/oneloop/oneloop_install.log` showed:
```
sed: can't read s;#QPKIND = 16;QPKIND = 16;g: No such file or directory
```

### Why

1. `Ninja`'s `src/ninja/types.hh` calls `std::terminate()` under `-DNINJA_NO_EXCEPTIONS` without `#include <exception>`, and `HEPToolsInstallers/installNinja.sh` overwrites `CXXFLAGS="${COMPILATIONFLAGS}"` and `CPPFLAGS='-DNINJA_NO_EXCEPTIONS -fPIC'`, discarding `conda.toml`'s `-D_LIBCPP_KEEP_TRANSITIVE_INCLUDES_LLVM23`. Under `Clang 23.1.6` + `libc++`, `<exception>` is no longer transitively included.
2. Both `installOneLOop.sh` and `installCOLLIER.sh` (plus `installPYTHIA8*.sh`) under `[ "$(uname)" == "Darwin" ]` invoke `sed -i ''`, which fails with GNU `sed` (provided by `recipes/base.toml` on `osx-arm64`), silently skipping `OneLOop`'s `QPKIND = 16` / `-fPIC` / `FC` edits and `COLLIER`'s `-fPIC` `CMakeLists.txt` edit.

### Fix

- Added `_patch_heptools_installers()` in [madgraph.py](../../recipes/madgraph.py), invoked right after extracting `vendor/OfflineHEPToolsInstaller.tar.gz` in `loop_tools()`:
  - Replaces `sed -i '' ` with portable `sed -i.bak ` across `HEPToolsInstallers/*.sh`.
  - Updates `installNinja.sh` to preserve `CPPFLAGS` (`${CPPFLAGS:+${CPPFLAGS} }-DNINJA_NO_EXCEPTIONS -fPIC`) and insert `#include <exception>` into `src/ninja/types.hh` after extracting `ninja.tar.gz`.
- Added `test_the_mac_madgraph_patches_heptools_installers` in [test_stack_build.py](../../tests/runner/test_stack_build.py).

### Verification

- Scratch builds of `OneLOop` (`sed -i.bak`), `Ninja` (serial `make` + `CPPFLAGS`), `COLLIER` (`sed -i.bak`, static + shared), `CutTools`, and `IREGI` all succeeded before applying the fix.
- `/Users/Rajnoor/Himinbjorg/base/.pixi/envs/default/bin/pytest tests/runner/test_stack_build.py -k "rebuild or test_the_mac_ or test_the_base_gives_the_unprefixed_binutils" -v`: 7 passed (`87 deselected`).
- Full `madgraph` build with the updated `HEPToolsInstallers` running in the user's terminal (`packages=@primary`).

