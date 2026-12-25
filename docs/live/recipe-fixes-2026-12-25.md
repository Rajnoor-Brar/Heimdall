---
id: live-recipe-fixes-2026-12-25
summary: LHAPDF's second data path, {cmake_prefix} joined by a colon, JETSCAPE's patch
affects: build-fixes, build-fixes-generators, stack
---

# Recipe fixes from a build on the lab PC, 2026-12-25

**Now holds:**
- **LHAPDF's data folder has a second name.** Its recipe puts the sets in `data/LHAPDF`, but 6.5.6's `lhapdf-config --datadir` always says `share/LHAPDF`. SuperChic then fails to configure, and Whizard turns LHAPDF off with no failed step, while the recipe's `links` check still passes. The LHAPDF recipe now links `share/LHAPDF` to the data folder. A Whizard built before the link needs `--rebuild whizard`; its log must say `LHAPDF (PDF sets)    :   yes`.
- **`{cmake_prefix}` is joined by `:`.** Recipes give it as the variable `CMAKE_PREFIX_PATH`, which CMake splits as it does `PATH`; joined by `;` it named no folder, and JETSCAPE did not find Pythia 8.
- **JETSCAPE 4.0.2 has a patch:** its TRENTo calls `std::find` without `<algorithm>`, which GCC 15 refuses.

**Stable pages need:** `build-fixes`: LHAPDF's link. `build-fixes-generators`: JETSCAPE's patch.
