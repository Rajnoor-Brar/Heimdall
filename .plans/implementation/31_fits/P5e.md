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

### P5e.1 The fit engine (M)
- **Acceptance:**
  - `engine/fit.py`: models `pol0`–`pol5` (numpy's weighted least squares, no library), and `exp`, `gauss`, `power` and expressions in `x` with named parameters (parsed by `ast` into a numpy function: names and arithmetic only, never `eval`) minimised by iminuit's `LeastSquares` on the bins in `range`, errors from the bins.
  - The result holds the parameters, their errors and covariance, χ², ndf, and the fit's validity.
- **Check:** `PYT tests/runner/test_engine_fit.py`: known parameters recovered from generated bins within 1σ; an invalid fit said, not drawn.
- **Files:** `framework/plot/engine/fit.py`; the test; iminuit in `recipes/settings.toml`'s `python_packages` (the download named at the round's gate: file, source, size).
- **Seam:** `fit(series, model, range)`.
- **Blocked by:** P5e.0 (polynomials need only numpy and go ahead without it).
- **Log:**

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
