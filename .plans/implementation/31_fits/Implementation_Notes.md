# Implementation Notes

Each decision made off the plan: its date, step, why and where.

## 2026-12-02 · P5e.0 · iminuit not installed into the stack
The plan's assumption 1 (a venv and `python_packages`) does not hold: the base is conda, so `bifrost -python iminuit` writes Himinbjorg's `machine.toml` (`base_pypi`) and makes the whole base again with pixi. The invariants forbid rewriting `machine.toml`, and a re-solved base is what every built app links against. Left to the developer. The wheel (`iminuit-2.33.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`, 469 137 bytes, PyPI, numpy alone) is in `forge/scratch/mpl-only/wheel/`, and installed into `forge/scratch/mpl-only/iminuit-site` for this round's test runs only (`PYTHONPATH`). Without it, the iminuit models are invalid and say "needs iminuit"; the polynomials need numpy alone.

## 2026-12-02 · P5e.1 · iminuit's MIGRAD on our own χ², not LeastSquares
The plan names iminuit's `LeastSquares`. It reads a model's parameter names from its signature, and an expression's function takes them as an array, so the χ² is written in `fit.fit` (the same sum) and given to `Minuit` with `name=`, `errordef = LEAST_SQUARES`. Same minimum, same errors.

## 2026-12-02 · P5e.1 · start values
A gauss starts at the bins' maximum, weighted mean and RMS; an exp at the first bin's value and b = 0; everything else at 1. `start = { … }` overrides any of them.

## 2026-12-02 · P5e.2 · an unknown curve refused when the page is drawn
The plan has the fit's curve checked at plan time. The labels a curve gets are made when the page's document is (quantities, `{placeholders}`), so `plot_checks` checks the keys, model and values, and the engine refuses an unknown curve at the page (a refused page, said as others are).

## 2026-12-02 · P5e.2 · fits.csv: one row per parameter
`statistics/<set>/fits.csv` is long: one row per fitted parameter, each with its fit's page, label, curve, model, range, χ², ndf and validity. Fits with different models then share one set of columns. It is written from the engine's numbers in the stats stage's process (`Page.computed`). A table remade from stats.json files alone (no engine run) has none.

## 2026-12-02 · P5e.2 · the box at the lower left
`show = "box"` puts every such fit's numbers in one box at the frame's lower left, at the legend's text size. A falling spectrum's empty corner is the upper right, which the legend usually holds. A `fits.box_at` key can follow if asked.

## 2026-12-02 · P5e.2 · fits enter the set's stamp
The stats stage keeps a set whose stamp is unchanged. The stamp held each page's stats.json, which fits do not touch, so a changed `[[plot.fits]]` kept a stale `fits.csv`. The test caught it. `stamp_of` now adds each page's fits, only when a page has some, so the stamp of a set without fits is unchanged by this. (`code_hash` changes anyway with `statstable.py`, so every set is measured once again after this round.)
