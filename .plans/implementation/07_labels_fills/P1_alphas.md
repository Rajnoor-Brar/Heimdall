# Phase 1 · The alphas

Verified when: Paint and mpl read `band_alpha` from the style, both default to 0.25, and the only pages that changed against R1 are those with a band.

### Step 1.1 · EPS with an alpha below 1, a probe (XS, no code)
- **Acceptance:** one fixture page with `errors = "band"` drawn by Paint as EPS into scratch; what the EPS shows for the band (opaque, hatched, absent), by `gs -sDEVICE=png16m` of it, written in this log (R11).
- **Blocked by:** 0.1.

### Step 1.2 · `band_alpha` and `fill_alpha`, 0.25 in both backends (S; the commit that changes existing pages) ⏸
- **Acceptance:** R2 for the two alpha keys. Paint's two sites (`Draw.hh:278, 295`) and mpl's two (`backend.py:494, 524`) read `band_alpha`; `fill_alpha` exists for phase 2. Against R1, the pages with a band (errors or envelope or merge) changed and no other did; the commit's message says every band goes from 0.2 (mpl) or 0.3 (Paint's envelope) to 0.25.
- **Files:** `src/Apps/Paint/Draw.hh`, `Page.hh` or `Style.hh`, `base.toml`; `framework/plot/mpl/backend.py`, `backend.toml`; `docs/reference/` (regenerated); `docs/live/titles-fills.md` (begun); `tests/integration/test_paint.py`.
- **Test seam:** a page document with `band_alpha = 0.5` drawn by Paint and by mpl: Paint's output and mpl's saved figure both carry it (mpl: the `PolyCollection`'s alpha read in-process; Paint: the pixel value of a band in the PNG against the background, coarsely).
- **Check:** `make -n` shows only Paint; build it; alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_paint.py tests/integration/test_plot_stage.py`
- **Blocked by:** 1.1.
- **⏸ Milestone:** report which pages changed, from R1's hashes; then 2.1.

## Log
- **1.1 done (probe, no code).** The fixture's band pages drawn by Paint as EPS (`R1_BACKEND=root R1_FORMATS=eps,png`, `forge/scratch/07/eps-probe/`), rendered by `gs -sDEVICE=png16m -dEPSCrop -r100`: **the band is opaque.** ROOT's PostScript writes no transparency (no `setopacity`, `/ca` or soft mask in the file): `SetFillColorAlpha(…, 0.25)` comes out as the full colour, so each band hides the curve lines and the other curve's band under it, where the PNG shows them through. R11's note for `band_alpha` and `fill_alpha`: "EPS has no transparency: a band or fill is drawn opaque there; use pdf, png or svg".
