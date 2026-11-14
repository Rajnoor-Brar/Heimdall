# Phase 2 · `fill`

Verified when: a page with `fill = "zero"` and one with `"axis"` are drawn by root and by mpl and shade the same bins; a voided bin leaves a gap; the legend shows a box; `"zero"` on a log axis is refused.

### Step 2.1 · The keys, on the style and on looks (S)
- **Acceptance:** R2 for `fill`, R3, R4. The keys reach the page document per curve (in its `style`, `plot.py:968`).
- **Files:** `framework/runner/sweep.py` (`check_curve_style` `:176`), `framework/runner/plot.py` (the curve's style; the page check), `src/Apps/Paint/base.toml`; `tests/runner/test_sweeps.py`, `tests/runner/test_plot.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_sweeps.py tests/runner/test_plot.py -k fill`
- **Blocked by:** 1.2.

### Step 2.2 · Paint and mpl draw it (M)
- **Acceptance:** Design P2's drawing, R6. A test compares the two backends coarsely: the same bins shaded (a pixel column a bin, inside the frame, against the background). The Run's `statistics/` is unchanged by a fill (sha256). Against R1, no page without a fill changed.
- **Files:** `src/Apps/Paint/Draw.hh`, `Page.hh`; `framework/plot/mpl/backend.py`; `docs/live/titles-fills.md`; `tests/integration/test_paint.py`, `tests/integration/test_plot_stage.py`.
- **Check:** `make -n`, build Paint; alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_paint.py tests/integration/test_plot_stage.py -k fill`
- **Blocked by:** 2.1.

## Log
- **2.1 done.** `curves.fill = "none"` in `base.toml` (`none | zero | axis`); `plot.STYLE_CHOICES` holds it, and `plot.STYLE_RANGES` holds both alphas at [0, 1] (the Python check of a style layer). `sweep.LOOK_KEYS` (`colour`, `line`, `width`, `fill`, `fill_alpha`, `fill_colour`) is what `check_curve_style` takes and what a curves filter's styled value may carry (`STYLE_KEYS`), with R3's checks; `CURVE_FILLS`. They reach the page document in the curve's `style` through `_curve_look`, as the line keys do (Paint and mpl ignore a look key they do not read). R4: `plot._check_fills(name, document, style)` in `written`, before the page document is written: a page with `logy` and a curve whose fill (its look's, else the style's) is `zero` is refused, naming the page and, in `where`, the curve. Schema (`[quantity].styles`, `[plot.looks]`) and reference regenerated; the live doc (V365, V366). Tests: `test_sweeps.py` (a styled value's fill keys, three refusals), `test_plot.py` (a look's refusals, its keys reaching the curve, the style's checks, six fill × logy cases): `-k fill` 13 passed. Old code: `a style has no key 'fill_alpha'` … and `module 'runner.plot' has no attribute '_check_fills'`, 13 failed. The fast suite: 2638 passed, the two baseline failures, 11 skipped.
