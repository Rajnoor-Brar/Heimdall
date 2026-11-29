# P3: matplotlib's rows, in both backends

Verified when each of the audit's 5.3 rows (but secondary axes) is one style key that both backends draw, with its row of `test_one_meaning.py` passing.

## P3.1 Background, transparency, aspect · S
- **Acceptance:**
  - `page.background = "#rrggbb" | "#rrggbbaa" | "none"`, default `"#ffffff"` (an `aa` gives a translucent background, P2.6):
    - mpl uses `facecolor`, and `transparent=True` for `"none"`;
    - Paint fills the canvas and pads, or uses `SetFillStyle(4000)` on each for `"none"`, so a PNG has alpha and a PDF has no fill;
  - `page.aspect = "auto" | number`: the main frame's height over its width. A number needs `page.size`'s second entry to be `"auto"`, and then the page's height follows from the width, the margins, the aspect and `ratio.heights`. Anything else is refused, naming both keys;
  - both keys go into `base.toml` with a comment, and Paint is rebuilt.
- **Files:** `src/Apps/Paint/base.toml`, `Style.hh`, `Draw.hh`, `framework/plot/mpl/backend.py`, `framework/runner/plot.py` (`style_of`'s check of `"auto"`), `tests/integration/test_one_meaning.py` (the rows).
- **Check:** the Paint rebuild; the slow drawing suites; `test_one_meaning.py`.
- **Seam:** a PNG drawn with `"none"` has an alpha channel with transparent corners, in both backends (read with `PIL` if in the env, else `matplotlib.image.imread`).
- **Blocked by:** P2.6.
- **Pickup (2026-11-24, probed in a ROOT macro, nothing built):**
  - ROOT's batch PNG is RGB only: a canvas with `SetFillStyle(0)` or a translucent fill saves opaque.
  - SVG and PDF are fine: fill style 0 writes no background rect, and a translucent fill writes `fill-opacity`.
  - So for a PNG whose background is not opaque, Paint draws the raster pass twice, on a white and then a black canvas fill (`TASImage::FromPad`).
    - Alpha is `1 - (white - black) / 255` and the colour is `black / alpha`. Then lay the page's background (its `aa`, 0 for `"none"`) under that.
    - Write the RGBA PNG with libpng: add `// requires: root toml pkg:libpng` to `main.cc`. pkg-config knows libpng 1.6.59 in the base env.
    - `TASImage::WriteImage` drops the alpha, even when written into its own ARGB buffer.
  - Use `gStyle->SetFrameFillStyle(0)`, so the frame shows the background.
  - Aspect:
    - with `page.size = [w, "auto"]`, `H = (aspect·w·(1-l-r)·(mh+rh)/mh + gap/72) / (1-t-b)` with a ratio pad, and `aspect·w·(1-l-r)/(1-t-b)` without one;
    - mpl's gridspec gives the same split;
    - Paint resolves it once the page's `ratio` is read (`Page.hh:160`), and `--dump-style` keeps `"auto"`;
    - `Style.hh`'s `pair` must accept `"auto"` in the second place, and `plot.check_style` too.
- **Log:** 2026-11-24. `page.background` and `page.aspect` in `base.toml`, Paint (`Style.hh`, `Draw.hh`'s `background`, `save`, `savePngWithAlpha`, `writeRgba`), mpl (`_size`, `_rgba`, `savefig`'s `transparent`/`facecolor`) and the runner (`check_style`, `style_of`'s pairing of the two keys). Adapted: a PNG's alpha comes from drawing the page on white and on black (ROOT's batch PNG is RGB, checked in a macro), written with libpng from the base env; `TImage::Create` (ROOT's plugin) rather than `TASImage`, which Paint's ROOT flags do not link. The pads were already unfilled; the frame is now unfilled too (`SetFrameFillStyle(0)`), which changes nothing on white. Checks: `test_a_png_keeps_the_backgrounds_alpha` (none, translucent, opaque × 2 backends), `test_page_aspect_sets_the_height_from_the_frames_width` (with and without a ratio pad × 2), `test_page_aspect_and_an_auto_height_come_together`, `test_one_meaning.py`'s `page.aspect` and `page.background` rows.

## P3.2 Ticks and grids · S
- **Acceptance:**
  - `axes.ticks = { x = "auto" | N, y = "auto" | N }`, at most N labelled major ticks with 5 minor each:
    - mpl uses `MaxNLocator(N)` with `AutoMinorLocator(5)`;
    - Paint uses `SetNdivisions(N + 100 * 5)`;
    - `"auto"` is each backend's own choice, as today;
  - `axes.grid = "none" | "major" | "both"`, default `"none"`: mpl uses `ax.grid(which=…)`, and Paint uses `SetGridx/y`, with minor grids drawn as a second pass at the minor ticks if ROOT draws only major ones;
  - Paint is rebuilt.
- **Files:** as P3.1.
- **Check:** as P3.1.
- **Seam:** `test_one_meaning.py`'s `axes.ticks` row (`CHANGED`: `{ x = 3, y = 3 }`) and `axes.grid` row (`"both"`). Each backend's PNG differs from the default's.
- **Blocked by:** P3.1.
- **Log:** 2026-11-24. `axes.ticks.x`, `axes.ticks.y` and `axes.grid` in `base.toml`, Paint (`style`, `minorTicks`, `grid`, also on heat maps) and mpl (`_axes`). Adapted: mpl takes ROOT's step (`transforms._step`, a `MultipleLocator`), not `MaxNLocator`, so both label the same ticks (0, 2, 4 for N = 3 on the fixture); a log axis keeps its decades in both. The grid's colours and width (`#b0b0b0`, `#dddddd`, 0.5 pt) are fixed in both, not keys. Checks: `test_one_meaning.py`'s three rows, `test_ticks_grid_aspect_and_background_are_checked`; pages looked at (`scratchpad/p32.png`).

## P3.3 `axes.scale`, with symlog and logit (N9) · M
- **Acceptance:**
  - the style key `axes.scale = { x = …, y = …, z = … }`, each `"linear"`, `"log"`, `"symlog"` or `"logit"`. Its default is the analysis's `.plot` `LogX`, `LogY` or `LogZ` where it says one, else `"linear"`;
  - `axes.symlog_linear = number`, default 1.0, is the linear region's half-width;
  - mpl uses `set_xscale`/`set_yscale`, with `linthresh` for symlog;
  - Paint draws symlog and logit as a transform of the coordinates. `Transform.hh` gains pure functions `symlog(v, t)` and `logit(v)` and their inverses. The drawn curves are the transformed values, the frame's native axis is hidden, and a `TGaxis` is labelled at the transformed positions of round values (powers of ten either side of the linear region; for logit, 0.01, 0.1, 0.5, 0.9 and 0.99, and more as the range widens). Linear and log stay ROOT's own `SetLog`;
  - `[plot] logx`, `logy` and `logz` and a figure's `logx` and `logy` are deleted from the schema, and their readers in `plot.py` read `axes.scale`. P5 rewrites the work dirs' keys;
  - Paint is rebuilt.
- **Files:** `src/Apps/Paint/Transform.hh`, `Draw.hh`, `Style.hh`, `base.toml`, `framework/schema/run.toml`, `framework/runner/plot.py`, `framework/plot/mpl/backend.py`, `tests/runner/test_plot.py`, `tests/integration/test_paint.py`.
- **Check:** the Paint rebuild; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py`, then the slow drawing suites and `test_one_meaning.py`'s `axes.scale` rows (one for each value).
- **Seam:** a C++ test `tests/cxx/test_paint_scale.cc`, written as `tests/cxx/test_paint_statistics.cc` is, of `symlog` and its inverse round-tripping, to 1e-12, over −1e6…1e6 with `t = 1`, and of `logit` over 1e-6…1 − 1e-6.
- **Blocked by:** P3.2.
- **Log:** 2026-11-24. `axes.scale.{x,y,z}` and `axes.symlog_linear` in `base.toml`, Paint (`Transform.hh`'s `Scale`, `scaled`, `ticksOf`, `tickLabel`, `insideLogit`; `Page.hh` resolves the scale; `Draw.hh`'s `scaledAxis`, the grid at the scale's ticks, `points` and bands with `errUp`), mpl (`_scale`, `_set_scale`), the runner (`plot.scale_of`, `check_style`'s choices, the heat map's refusal; `[plot].logx/logy/logz` deleted from the schema, a metric page kept linear). Adapted: `"auto"` is the default and means the page's own `.plot` flag, which the page document still carries; Paint labels with TLatex and ticks with TLines over a hidden native axis, not a `TGaxis` (a `TGaxis` can only be linear or log); heat maps take linear or log only. Checks: `tests/cxx/test_paint_scale.cc` (exit 0); `test_plot.py`, `test_migrate.py`, `test_docs.py` (961 and 585 passed); `test_one_meaning.py`'s four rows and `test_symlog_and_logit_axes_are_drawn_by_both_backends`, `test_a_heat_maps_axes_are_linear_or_log` (14 passed); pages looked at (`scratchpad/scales2.png`).
