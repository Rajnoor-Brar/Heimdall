---
id: live-recipe-fixes-2026-12-25
summary: LHAPDF's second data path, and {cmake_prefix} joined by a colon
affects: build-fixes, build-fixes-generators, stack
---

# Recipe fixes from a build on the lab PC, 2026-12-25

**Now holds:**
- **LHAPDF's data folder has a second name.** Its recipe puts the sets in `data/LHAPDF`, but 6.5.6's `lhapdf-config --datadir` always says `share/LHAPDF`. SuperChic then fails to configure, and Whizard turns LHAPDF off with no failed step, while the recipe's `links` check still passes. The LHAPDF recipe now links `share/LHAPDF` to the data folder. A Whizard built before the link needs `--rebuild whizard`; its log must say `LHAPDF (PDF sets)    :   yes`.
- **`{cmake_prefix}` is joined by `:`.** Recipes give it as the variable `CMAKE_PREFIX_PATH`, which CMake splits as it does `PATH`; joined by `;` it named no folder, and JETSCAPE did not find Pythia 8.

**Stable pages need:** `build-fixes`: LHAPDF's link.
