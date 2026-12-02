# P5e · Fits: item 4 (Q11)

From [design plan 16's P5](../../design_plans/16_mpl_only/P5_expansion.md), moved here 2026-11-30 (this file owns these steps now). Shared rules: [mpl_common.md](../mpl_common.md). New keys go into `framework/plot/style/base.toml` (a look key) or `framework/schema/run.toml` (what is drawn), the explain pages, and `tests/runner/test_style_read.py`.


### P5e.0 iminuit, named and installed (XS)
- **Acceptance:**
  - `pip download iminuit --no-deps -d ~/Himinbjorg/forge/scratch/mpl-only/wheel/` (with the stack's venv python) prints the wheel's exact file name; its size is read with `ls -l`. Both go in this step's log before anything is installed.
  - Installed only if the wheel is at most 2 MB and `pip show` lists no requirement but numpy; installed by `bifrost -python iminuit` (`framework/runner/bifrost.py:5`, `:161`), which records it in `python_packages`.
  - `grep -n "python_packages\|venv" framework/runner/identity.py` shows the venv's package set enters no identity or seed; if it does, the step is blocked.
- **Check:** `python -c "import iminuit; print(iminuit.__version__)"` with the stack loaded.
- **Files:** `recipes/settings.toml` (by bifrost).
- **Seam:** the import.
- **Blocked by:** round 30. **Blocked** if PyPI is unreachable (it was from this machine on 2026-11-30: HTTP 000), the wheel is over 2 MB, or it needs another package: P5e.1's polynomials (numpy alone) are built, the rest of P5e.1 and P5e.2's iminuit models wait, and the round's report says so.
- **Log:**
  - 2026-12-02: `pip download iminuit --no-deps --only-binary=:all:` from PyPI: `iminuit-2.33.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`, 469 137 bytes (`ls -l`), in `forge/scratch/mpl-only/wheel/`. Its only requirement: `numpy>=1.21`. Under 2 MB.
  - `grep -n "python_packages\|venv" framework/runner/identity.py`: nothing. The package set enters no identity.
  - **Not installed into the stack.** The plan's assumption 1 does not hold here: `recipes/settings.toml`'s `base = "conda"`, so `bifrost -python iminuit` records it in Himinbjorg's `machine.toml` (`base_pypi`) and makes the whole base again with pixi (`bifrost.change`, `update_base`). That rewrites `machine.toml`, which the invariants forbid, and re-solves the base every built app links against. It is left to the developer: `bifrost -python iminuit`.
  - For this round's tests alone, the wheel is installed into scratch: `pip install --no-deps --no-index --target forge/scratch/mpl-only/iminuit-site`, put on `PYTHONPATH` only for the runs that test the iminuit models. `import iminuit` gives 2.33.0 there. Without it, the iminuit models say so and the polynomials work (numpy alone).

### P5e.1 The fit engine (M)
- **Acceptance:**
  - `engine/fit.py`: models `pol0`–`pol5` (numpy's weighted least squares, no library), and `exp`, `gauss`, `power` and expressions in `x` with named parameters (parsed by `ast` into a numpy function: names and arithmetic only, never `eval`) minimised by iminuit's `LeastSquares` on the bins in `range`, errors from the bins.
  - The result holds the parameters, their errors and covariance, χ², ndf, and the fit's validity.
- **Check:** `PYT tests/runner/test_engine_fit.py`: known parameters recovered from generated bins within 1σ; an invalid fit said, not drawn.
- **Files:** `framework/plot/engine/fit.py`; the test; iminuit in `recipes/settings.toml`'s `python_packages` (the download named at the round's gate: file, source, size).
- **Seam:** `fit(series, model, range)`.
- **Blocked by:** P5e.0 (polynomials need only numpy and go ahead without it).
- **Log:**
  - 2026-12-02: `framework/plot/engine/fit.py`: pol0–pol5 by weighted least squares (numpy), exp, gauss, power and `ast`-parsed expressions by iminuit's MIGRAD and HESSE on the χ² (Notes); `Fit` with values, errors, covariance, χ², ndf, validity and why; `band` from the covariance.
  - Check: `tests/runner/test_engine_fit.py` passes with iminuit from scratch on `PYTHONPATH` (P5e.0); its iminuit test is skipped without it, and the "needs iminuit" case is tested either way.

### P5e.2 Fits declared and drawn (M)
- **Acceptance:**
  - `[[plot.fits]] curve, model, range, draw = "line" | "band", show = "legend" | "box" | "none", label` is checked at plan time (unknown curve, bad expression).
  - The line is drawn over the range, the band ±1σ from the covariance. Parameters and χ²/ndf appear in the legend entry or an `AnchoredText` box. The ratio pad can take `reference = "fit:<label>"`.
  - `statistics/<set>/fits.csv` holds every fit's numbers, and the method record names the model and range.
- **Check:** `PYT tests/integration/test_plot_stage.py -k fits tests/runner/test_mpl_drawing.py -k fit`.
- **Files:** `run.toml`, `plot_checks.py`, `plot_pages.py`, `engine/page.py`, `backend.py`, `statstable.py`.
- **Seam:** a set with a fit: its csv and its page.
- **Blocked by:** P5e.1.
- **Log:**
  - 2026-12-02: `[[plot.fits]]` (`run.toml`, `plot_checks.check_fits`, `page_settings`); the engine's `PageFit`, `_fits`, `method["fits"]`, and a pad's `fit:<label>` reference; the backend's `_fits` (dashed, ±1σ band), legend entries and `_fit_box`; `statistics/<set>/fits.csv` (`statstable.fit_rows`) and each page's fits in the set's stamp, so a changed fit measures the set again.
  - Check: `test_plot_stage.py -k fits` and `test_mpl_drawing.py -k fit` pass, and fail on the old code (stashed).
