---
id: live-fits
summary: fits of a page's curves: polynomials by numpy, other models by iminuit; drawn, shown and written to fits.csv
affects: plots-curves, plot-backends, plots-data
issue: none
---

# Fits (live)

## Now holds

- **The fit engine** (round 31 P5e.1, `plot/engine/fit.py`): `fit(series, model, range, start)`.
  - `pol0` to `pol5` are fitted by weighted least squares in numpy alone.
  - `exp` (a·exp(b·x)), `gauss` (a·exp(−½((x−mu)/sigma)²)), `power` (a·x^b) and expressions in x are fitted by iminuit's MIGRAD, then HESSE, on the bins' χ².
  - An expression is parsed by `ast`, never `eval`. It may hold names, numbers, + − × ÷ ** and exp, log, sqrt, sin, cos; anything else is refused. Its parameters are its names other than x, in order of first appearance.
  - The bins taken: those whose centres lie in the range, with a finite value and an error above 0.
  - The result holds the parameters, their errors and covariance, χ², ndf, and whether it is valid. Too few bins, a MIGRAD that did not converge, or an inaccurate covariance make it invalid, with the reason.
  - iminuit is one of `python_packages` (recipes/settings.toml) since 2026-12-02. Without it, every model but the polynomials is invalid and says "needs iminuit".
- **Fits declared** (P5e.2): `[[plot.fits]]` (a figure's own list replaces [plot]'s). Each entry is a table:
  - `curve`: a curve's label; the first curve when left out.
  - `model`, `range = [low, high]` (all the curve's bins when left out), and `start = { parameter = value }`.
  - `draw = "line" | "band"`, `show = "legend" | "box" | "none"`, and `label` (default "<model> fit").
  - When the errand is checked (`plot_checks.check_fits`), an unknown key, a model that does not parse, or a bad value is refused. An unknown curve is refused when the page is drawn.
- **Drawn** (mpl):
  - A valid fit is a dashed line in its curve's colour over its range (within the frame's x), with `draw = "band"` its ±1σ band from the covariance at the curve's band alpha.
  - `show = "legend"`: the legend entry is the label, each parameter as value ± error, and χ²/ndf. `"box"`: the entry is the label alone, and the numbers sit in a box at the frame's lower left. `"none"`: no entry.
  - An invalid fit is not drawn, and the page's warnings say why.
- **A pad against a fit:** a pad's `reference = "fit:<label>"` compares with the fit on its curve's bins (see [pads](pads.md)).
- **The numbers:** the method record's `fits` lists each fit's label, curve (numbered from 1), model, range and validity, only on a page with fits. `plots/<set>/fits.csv` has one row for each fitted parameter: page, fit, curve, model, lo, hi, chi2, ndf, valid, parameter, value, error. A set without fits has no such file. It is written from the engine's numbers in the plot stage's process, as the set's pages are measured (round 42: fits are plot's; a stat set has none).

## Decisions

- **V501** Round 31's choices: iminuit's MIGRAD minimises Heimdall's own χ² (`errordef = LEAST_SQUARES`), not `LeastSquares`, which reads names from a signature; a gauss starts at the bins' maximum, mean and RMS, an exp at the first bin and b = 0, any other parameter at 1; a fit's unknown curve is refused at its page; `fits.csv` holds one row per parameter; `show = "box"` puts the numbers at the frame's lower left; a set's fits are in its stamp. Gave up: checking the curve at plan time.

## Stable pages need

- `plots-curves`: `[[plot.fits]]` and its keys.
- `plots-data`: `fits.csv` beside a plot set's pages.
- `plot-backends`: `_fits`, `_fit_box`; the environment page: iminuit as an optional package.
