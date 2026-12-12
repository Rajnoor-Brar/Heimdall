---
id: live-recipes
summary: round 58: one recipe system and one installer; what the recipes, the engine and the installer now hold
affects: stack, base, build-fixes, platforms, toolkits, environment
issue: I-80, I-60, I-61
code: recipes/build_stack.py, recipes/settings.toml
---

# One recipe system, one installer (live)

## Now holds

- `pdf_sets` is the developer's sets (2026-12-11) and the sets Heimdall reads itself: `CT14lo` (Pythia8's and
  pdfsets' checks), `CT10` and `cteq6l1` (Whizard's configure), `CT14nlo`, `CT18NLO`, `PDF4LHC21_40` (tests, fixtures).
  `tests/runner/test_recipes_load.py` holds the second part.

- A recipe's `exports = { VAR = "…" }` (placeholders filled) is written, when the package is built, into
  `stack/.stamps/exports` (`<package> <VAR> <value>`, a rebuild replacing its own lines); `env/heimdall_env.sh`
  exports each after its own defaults. Not in the digest.
- LHAPDF is built with `--datadir={install}/data`: its own data folder, where `lhapdf install` puts the sets, is
  `stack/LHAPDF/data/LHAPDF`, and its `exports` sets `LHAPDF_DATA_PATH` there. A stack whose LHAPDF was built before
  keeps `share/LHAPDF` (no exports line) until it is rebuilt.

## No longer holds

- The lab PC's earlier sets that nothing in the repo reads (`CT18NNLO`, the `MSTW2008lo*_nf*` family,
  `nNNPDF30_nlo_as_0118_A208_Z82`) are not installed by default; a machine adds them in `machine.toml`'s `pdf_sets`.

## Decisions

- Every TOML under `recipes/` must load (`test_recipes_load.py`).

## Stable pages need

- `setup/stack.md`: the PDF sets' rule.
