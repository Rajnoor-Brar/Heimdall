---
id: live-recipe-fixes-2026-12-25
summary: LHAPDF's second data path, {cmake_prefix} joined by a colon, JETSCAPE's patch, and MadGraph 7 with everything its prompt would install
affects: build-fixes, build-fixes-generators, stack
---

# Recipe fixes from a build on the lab PC, 2026-12-25

**Now holds:**
- **LHAPDF's data folder has a second name.** Its recipe puts the sets in `data/LHAPDF`, but 6.5.6's `lhapdf-config --datadir` always says `share/LHAPDF`. SuperChic then fails to configure, and Whizard turns LHAPDF off with no failed step, while the recipe's `links` check still passes. The LHAPDF recipe now links `share/LHAPDF` to the data folder. A Whizard built before the link needs `--rebuild whizard`; its log must say `LHAPDF (PDF sets)    :   yes`.
- **`{cmake_prefix}` is joined by `:`.** Recipes give it as the variable `CMAKE_PREFIX_PATH`, which CMake splits as it does `PATH`; joined by `;` it named no folder, and JETSCAPE did not find Pythia 8.
- **JETSCAPE 4.0.2 has a patch:** its TRENTo calls `std::find` without `<algorithm>`, which GCC 15 refuses.
- **MadGraph 7 comes with what its prompt would install**, so a first process asks nothing: the loop libraries MadGraph 5 has (Ninja, OneLOop, COLLIER, CutTools, IREGI, QCDLoop), NinjaRS, TIRust, RunningCoupling, MadSTR, pyamplicol and MadtRex, beside madspace. Contur is linked where the base has it. NinjaRS and TIRust need Rust, which joins the base with this recipe; adding it moved no other package there. They compile about ten git repositories, several hundred MB, into `forge/cargo`. MadGraph 7's prompt exits 0 after a failed `install`, so `recipes/madgraph7.py` reads what it printed. MadGraph 5's `-DNOPLUGIN` is not needed: MadGraph 7's shower driver compiles as it is.

**No longer holds:** that MadGraph 7's loop libraries and pyamplicol are left to its prompt.

**Stable pages need:** `build-fixes`: LHAPDF's link. `build-fixes-generators`: JETSCAPE's patch, and what MadGraph 7 installs and why.
