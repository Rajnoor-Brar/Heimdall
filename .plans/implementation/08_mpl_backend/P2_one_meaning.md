# P2: one key, one meaning

Verified when a test proves that every `base.toml` key changes what both backends draw, and the known differences are closed.

## P2.1 The reader test · M
- **Acceptance:**
  - a slow test, `tests/integration/test_one_meaning.py`, lists every leaf key of `src/Apps/Paint/base.toml`. For each one, it draws one fixture page with both backends at `page.dpi = 50`: once as `base.toml` has it, and once with the key changed to a value from a table `CHANGED` in the test, one entry per key. It asserts that each backend's PNG differs between the two;
  - a key with no `CHANGED` entry fails the test, so a new key must say how it shows;
  - a key one backend leaves unread fails it, naming the backend and the key.
- **Files:** new `tests/integration/test_one_meaning.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/integration/test_one_meaning.py`. It fails for the keys P2.2 to P2.6 and P3 add or fix, and each of those steps makes its row pass. The log keeps the list of failing keys after P1.2, as the round's to-do.
- **Seam:** the PNGs, compared by their pixels (read with PIL, which matplotlib needs, so it is in the env), not their bytes, so file metadata never counts as a difference. The test's failure is proven once: a temporary `CHANGED` entry equal to `base.toml`'s value must fail, naming its key. It is then removed.
- **Blocked by:** P1.4, the developer's word.
- **Log:** 2026-11-24. All 42 keys pass in both backends today, so the to-do list is empty: `UNREAD` (strict xfail, by backend and key) is there for the keys later steps add. Adapted: a row may name keys it needs set first, drawn both times (`curves.band_alpha` with `errors = "band"`, `curves.fill_alpha` with `fill = "zero"`), and `curves.x_bars` is drawn over a dotted step: on a solid step its bar lies on the step and changes no pixel, in either backend (the SVG test of P1.4 sees it). The failure was proven with `text.title = 10.0` (base's): both backends' rows failed, naming it. Each key's page is drawn twice (base and changed, with its needs): 84 rows in about 100 s under load 60.

## P2.2 Bands and line widths (I-162, I-47) · S
- **Acceptance:**
  - mpl draws `curves.errors = "band"`: each curve's error as a `fill_between` band at `curves.band_alpha`, stepped as the curve, in the main and ratio pads, as Paint does;
  - `curves.width = W` gives a stroke of W points in both backends' PDFs. A test reads the PDF's content stream (`pypdf`, if in the env, or `zlib` over the stream, finding the `w` operator before the curves' paths). Both backends' widths are within 5 % of W. If Paint's is about twice W (I-47), Paint's line width scale is fixed in `Draw.hh` or `Style.hh` (ROOT's line width unit against points), and Paint is rebuilt.
- **Files:** `framework/plot/mpl/backend.py`, `src/Apps/Paint/Draw.hh` or `Style.hh` (if I-47 holds), new `tests/integration/test_line_width.py`.
- **Check:** the Paint rebuild if changed; `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/integration/test_line_width.py tests/integration/test_one_meaning.py`.
- **Seam:** the PDF's content stream. `test_line_width.py` reads the `w` operator before each curve's path in both backends' PDFs, at `curves.width = 1` and `3`. `test_one_meaning.py`'s `curves.errors` and `curves.width` rows pass.
- **Blocked by:** P2.1.
- **Log:** 2026-11-24. The band was already drawn by mpl (P2.1 found every row passing), so P2.2 is the widths. I-47 held, and more: ROOT strokes a PDF at width × `LineScalePS` × 0.25 pt, so Paint's pixel widths read 3–4 times heavy. `Look::line` now turns points into ROOT's unit per kind of file: pixels at the dpi for PNG and SVG (TSVG ignores the line scale, so it goes with the raster), tenths of a point under `SetLineScalePS(0.4)` for PDF and EPS, clamped to 1..99 (above 99 a TGraph draws an exclusion zone). Paint draws each page twice where both kinds are asked (`drawAs`, `heatmapAs`). Adapted, at the developer's word mid-step ("make default border stroke slightly lighter"): a new key `axes.frame_width`, 0.6 pt in `base.toml` (`heimdall:root` 0.24), for the frame and ticks in both backends. ROOT paints a histogram's axis line and ticks at width 1 whatever is set, so Paint hides them (alpha 0) and draws them again with `axesOver`: unlabelled `TGaxis` overlays, option `S` so they take the axis's tick length (without it a TGaxis ticks at 3 % of its length, ignoring `SetTickSize`; measured equal to ROOT's own ticks in `scratchpad/off`). Not `ImportAxisAttributes`: it shares the axis's `ChangeLabel` list, which both then free (an intermittent exit 129). `test_line_width.py` reads the `w` operator from both PDFs (zlib, the `cm` scale before the first stroke) at dpi 50 and 300; `test_one_meaning.py` has the `axes.frame_width` row. A test helper: at 0.6 pt mpl's left spine under a half-alpha fill is tinted, so `frame_of` also takes near-black pixels.

## P2.3 Corner titles; `best` · S
- **Acceptance:**
  - Paint anchors `top_right` and `top_center` to the frame. `Draw.hh`'s `edgeRight` is `st.right`, not `st.right + sideRoom`, for the corner and page titles, and the right-hand titles' column beside an outside legend keeps its own place. Paint is rebuilt;
  - `legend.position = "best"` is resolved by `plot.py` when it writes a page: of the four named corners, the one whose legend box (its entries' count × the text size × `legend.spacing`, by the widest label's estimated width) covers the fewest curve points of the main frame, in frame fractions, with ties going to `top-right`. The page then holds that corner, so neither backend sees `"best"`. mpl's own `loc='best'` call is deleted.
- **Files:** `src/Apps/Paint/Draw.hh`, `framework/runner/plot.py`, `framework/plot/mpl/backend.py`, `tests/runner/test_plot.py`.
- **Check:** the Paint rebuild; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py`, then the slow drawing suites.
- **Seam:**
  - a page whose curves fill the top right gets `top-left` (a unit test of the resolver over made-up curve points);
  - the corner titles' x in both backends' SVGs agrees to 1 % of the page width, for an `out-right` legend.
- **Blocked by:** P2.2.
- **Log:** 2026-11-24. Paint's corner and page titles take the frame's own left and right (`left`, `1 - right`), past any room an outside legend or the right titles took; a test checks it for `out-right` in Paint's PNG, to 6 px (ROOT's right-aligned text ends about 5 px short of its anchor, as in the seven-titles test). Adapted: `best` is resolved by Paint, not by `plot.py`, as `auto` is (Implementation_Notes, P1.3): only Paint knows the y range when the page is drawn. `bestLegend` in `Draw.hh` sizes the legend box in points from the page and margins (the main pad's share of `ratio.heights`), counts the data and curve points it covers in each of the four corners, and takes the fewest, ties to top-right, top-left, bottom-right, bottom-left; `main.cc` writes the choice into the ranges, which mpl draws (`chosen`). mpl's `loc="best"` branch is deleted. `test_paint_chooses_best_with_the_ranges` pins it on an eight-bin page.

## P2.4 Heat maps in mpl; one colour map · S
- **Acceptance:**
  - mpl draws a heat-map page, as `plot._heatmap` writes it:
    - `pcolormesh` over the 2D object's bins;
    - log z when the page's z scale is log;
    - a colour bar titled with its `ZLabel`;
    - x and y as a 1D page's;
  - a new style key `heat.map`, default `"viridis"`, with the choices `"viridis"` and `"cividis"`, goes into `base.toml` and the schema. Paint sets `gStyle->SetPalette(kViridis)` or `kCividis` from it, in place of `kBird`, and is rebuilt;
  - `plot.py`'s refusal of a heat map for mpl, if any (`grep -n "heat" framework/runner/plot.py framework/plot/mpl/*.py`), is deleted.
- **Files:** `framework/plot/mpl/backend.py`, `src/Apps/Paint/Draw.hh`, `src/Apps/Paint/Style.hh`, `src/Apps/Paint/base.toml`, `framework/schema/run.toml` (if style keys are listed there), `tests/integration/test_paint.py`.
- **Check:** the Paint rebuild; the slow drawing suites, and `test_one_meaning.py`'s `heat.map` row.
- **Seam:** `test_paint.py`'s `heat_map` page (`:404`, a `yoda.Histo2D`), drawn by both backends at `heat.map = "viridis"` and `"cividis"`. Each backend's PNG differs between the two, by pixels.
- **Blocked by:** P2.3.
- **Log:** 2026-11-24. mpl's `_heatmap` (`backend.py`) draws the page from the member's YODA file, which `plot._heatmap` now hands it (`sources=[yoda_of(plan)]`): `pcolormesh` of a `Histo2D`'s sum of weights or an `Estimate2D`'s value (App_yd2rt's TH2D contents), empty bins blank, log z, the colour bar titled `z_label` in a right margin 0.14 wider (Paint's), `x_range`, `y_range` widened to whole bins. Adapted: mpl's linear z range is ROOT's (least to greatest, ±10 % when one value), found when the fixture's map, uniform at 15 in every bin, drew 13.5–16.5 in Paint and 0–15 in mpl; the fixture now fills with weights `1 + i % 7`, a map with colours to show (changed with the test that needs it). `heat.map` (viridis | cividis) is in `base.toml`, `Style.hh` (checked), `STYLE_CHOICES`, and Paint's `SetPalette`; `heimdall:root` keeps the default (kBird is not a choice). The runner's "drawn by Paint only" skip is deleted, and a heat map Paint fails now falls back to mpl like a 1D page. Checks: `test_both_backends_draw_a_heat_map_in_heat_maps_colours` (both backends, both maps differ), `test_one_meaning.py`'s `heat.map` row (a `heat.*` key draws the 2D fixture both times), and `test_a_2d_object_is_a_heat_map_per_point` now draws with `["root", "mpl"]`. By eye (`forge/scratch/08/P2.4/heat_both.png`): cividis matches; ROOT's `kViridis` is darker at its low end than matplotlib's, ROOT's table, a signature. The stable guide `plots-figures` still says "Paint alone": listed under the live doc's "Stable pages need".

## P2.5 One colour grammar, markers by name (N8) · S
- **Acceptance:**
  - every drawing colour key (`base.toml`'s `curves.palette` entries and `data.colour`, a quantity's styles' `colour` and `fill_colour`, `[plot.looks]`, `fill_between[].colour`) takes `#rrggbb` or `#rrggbbaa`, in both. The schema refuses anything else, with `hint='write it as "#rrggbb", or "#rrggbbaa" with an alpha'`, and V67's mpl-only check is deleted. What the alpha does is P2.6's;
  - `framework/plot/markers.toml` maps each marker name to `{ root = N, mpl = "<marker>" }` (`circle` 20 `"o"`, `square` 21 `"s"`, `triangle-up` 22 `"^"`, `triangle-down` 23 `"v"`, `diamond` 33 `"D"`, `cross` 34 `"P"`, `star` 29 `"*"`, `open-circle` 24, `open-square` 25, `open-triangle-up` 26, the open ones with `fillstyle="none"`);
  - `data.marker` takes a name, and its default is `"circle"`. The runner writes the ROOT number into Paint's page, so Paint's C++ is unchanged, and mpl reads the matplotlib marker;
  - `base.toml`: `data.colour = "#000000"` and `data.marker = "circle"`.
- **Files:** new `framework/plot/markers.toml`, `src/Apps/Paint/base.toml`, `framework/runner/plot.py`, `framework/runner/config.py` (the colour check), `framework/plot/mpl/backend.py`, `framework/plot/mpl/transforms.py`, `tests/runner/test_plot.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_layers.py`, then the slow drawing suites.
- **Seam:** a table test in `test_plot.py`:
  - `#1f77b4` and `#1f77b480` are taken;
  - `kBlue`, `"4"`, `#1f77b` and `red` are refused, each with the hint;
  - `data.marker = "circle"` writes `20` into the page the runner writes for Paint, and mpl's transform gives `"o"`.
- **Blocked by:** P2.4.
- **Log:** 2026-11-24. One grammar, `#rrggbb` or `#rrggbbaa` (`sweep.COLOUR`, `is_colour`, `COLOUR_HINT`), checked in `check_curve_style` (styles, looks, `fill_between`) and in `plot.check_style` (`curves.palette`, `data.colour`); `transforms.validate`, `backend.validate`, `_ROOT_COLOURS` and `check_fill_between`'s `hex_only` are deleted. `base.toml`: `data.colour = "#000000"`, `data.marker = "circle"`. Adapted: `markers.toml` lives beside `base.toml` (`src/Apps/Paint/markers.toml`), not in `framework/plot/`, and Paint reads the name itself (`Style.hh`'s `markerStyle`) rather than the runner writing a number: Paint reads `base.toml` from the checkout, so a name there must mean something to it, and one file serves all three readers. ROOT's `TColor::GetColor` takes `#rrggbbaa` (it reads the first six digits; checked in `scratchpad/gc.C`), so Paint draws the new grammar now; Paint's `colour()` still takes ROOT names, which the runner no longer lets through, and P2.6 rewrites it. Only a real study's work dir's `legacy/` configs use ROOT names (read, not touched), outside the current schema. Checks: `test_every_drawn_colour_is_rrggbb_or_rrggbbaa_in_both_backends` (6 colours × 2 backends × 7 places), `test_data_marker_is_a_name_each_backend_draws_its_own_way`, `test_one_meaning.py`'s `data.marker` row (now `"square"`).
## P2.6 Alpha in a colour (N8, as answered) · M
The developer's word (2026-11-16): "also look into supporting alpha value (rrggbbaa) where they make sense (in case of conflict, any explicit transparency settings would override)". And (2026-11-23): "also curves themselves to be able to have alpha": a curve's line has an explicit alpha key of its own, not only its colour's `aa`.
- **Acceptance:**
  - **Where an alpha makes sense:** every colour that is drawn — lines, error bars, markers, fills, bands, the shading between curves, and the page's background. A colour's alpha is `aa / 255`.
    - `palettes.toml`'s own palettes (P4.1) stay opaque `#rrggbb`, because their contrast and ΔE scores are of opaque colours. A palette list written in a config may hold `#rrggbbaa`.
    - The report's and the terminal's colours (P4.3's `[report]` and `[terminal]`) are not drawn by a backend, and this step does not touch them. `[report]` holds opaque `#rrggbb` only, which P4.3's loader checks, and `[terminal]` holds rich style names.
  - **The rule, one function:** `plot.alpha_of(colour, explicit, default) -> float` gives the alpha of one drawn thing, as the first of:
    1. **an explicit alpha key that applies to it,** the most specific first:
       - for a curve's line, error bars and markers, a curve style's `alpha` (a new `LOOK_KEYS` entry, `sweep.py:177`, checked 0 to 1 as `fill_alpha` is), then `curves.alpha` (new in `base.toml`, default 1, so it counts only when a layer above `base.toml` sets it);
       - for the reference data, `data.alpha` (new in `base.toml`, default 1, the same rule);
       - for a fill, a curve style's `fill_alpha`;
       - for a shading, its `fill_between` entry's `alpha`;
       - then `curves.fill_alpha` or `curves.band_alpha`, **only when a layer above `base.toml` sets it**;
    2. **the colour's own alpha,** when it is `#rrggbbaa`;
    3. **`base.toml`'s default:** `curves.fill_alpha` for a fill or a shading, `curves.band_alpha` for a band, and 1 for a line, a marker or the background.

    So an explicit setting always wins over a colour's alpha, and a colour's alpha wins over a default that nobody set.
  - **What was set above `base.toml`:** `style_of` (P1.1) gains `above_base(layers) -> frozenset[str]`, the dotted keys that any layer above `base.toml` sets (the house style, the work dir's, the errand's `[plot.style]`, `--with`).
  - **The runner resolves, Paint draws:**
    - the runner writes each curve's resolved alphas into the page document, so Paint's C++ needs no layer origins;
    - `Page.hh`'s `Source` gains `alpha` (its line, error bars and markers) and `bandAlpha`, beside today's `fillAlpha`. Below 0 means "the style's", as `fillAlpha` already does (`Page.hh:30`);
    - the reference data's alpha comes from `data.colour`;
    - the background's comes from `page.background` (P3.1), whose `"none"` stays fully transparent;
    - each `fill_between` entry gets its resolved `alpha`.
  - **Paint:**
    - `Draw.hh`'s `colour(name)` (`:82`) becomes `rgba(name) -> {int index, double alpha}`. It takes the index of `#rrggbb` (`TColor::GetColor`) and the alpha from `aa`, or 1;
    - lines and markers use `SetLineColorAlpha` and `SetMarkerColorAlpha` with the page's `alpha`, where `:332-359` call `SetLineColor` and `SetMarkerColor` today;
    - bands and fills keep `SetFillColorAlpha` (`:290`, `:306`, `:326`, `:343`, `:580`), with the page's alphas;
    - EPS has no transparency, so there a line is drawn opaque as a band already is, and `base.toml`'s note says so for lines too. Paint is rebuilt.
  - **mpl:**
    - the backend passes each colour as its `#rrggbb` with `alpha=` the resolved alpha, at every `color=` / `ecolor=` / `fill_between` call (`backend.py:523-565`);
    - since matplotlib's `alpha=` replaces a colour's own alpha, the colour is never passed with its `aa` and an `alpha=` together.
  - **`base.toml`'s comments** on `palette`, `band_alpha` and `fill_alpha` say the rule in one line each, and the schema's colour notes (`run.toml:537-546`, `:748-760`) say it once, the others linking to it.
- **Files:** `framework/runner/plot.py` (`alpha_of`, `above_base`, the page writer), `framework/runner/sweep.py` (`LOOK_KEYS`, `check_curve_style`), `src/Apps/Paint/Page.hh`, `src/Apps/Paint/Draw.hh`, `src/Apps/Paint/base.toml`, `framework/schema/run.toml`, `framework/plot/mpl/backend.py`, `tests/runner/test_plot.py`, `tests/integration/test_one_meaning.py`, `docs/reference/` (regenerated).
- **Log:** 2026-11-24. New keys `curves.alpha`, `data.alpha` (1.0, range-checked in Paint's `Style.hh` and `plot.STYLE_RANGES`), and a look's `alpha` (`LOOK_KEYS`, checked 0 to 1 with `fill_alpha`; read by `Page.hh`). Adapted: the rule is applied where each backend draws, not resolved by the runner. "Set above `base.toml`" is exactly the page document's `[style]` table (the merged layers), which both backends already have: Paint keeps it (`Style::given`, `sets`) and mpl reads it (`_given`). So `plot.alpha_of`, `above_base` and per-curve `bandAlpha` in the page are not written; Paint's `alphaOf` (`Draw.hh`) and mpl's `_alpha` are the one rule twice, pinned by the same cases. Paint: `rgba(name)` (refuses anything but `#rrggbb(aa)`), `tinted` (`TColor::GetColorTransparent`) for lines, bars and markers; bands, fills and shadings by `SetFillColorAlpha` at their found alpha; `colour()` gone. mpl: each pen carries `alpha`, `band_alpha` and its fill's colour and alpha; a colour is passed as `#rrggbb` with `alpha=`. The background waits for P3.1, which does not exist yet. Checks: `test_mpl_finds_each_alpha_as_paint_does` (the table), `test_a_curve_is_drawn_at_its_alpha_by_one_rule` (6 cases × 2 backends, pixels at the blend level: a colour's own `aa`, `curves.alpha` over it, a look's over both, `fill_alpha`, a fill at its colour's `aa`, a look's `fill_alpha`), `test_one_meaning.py`'s `curves.alpha` and `data.alpha` rows (its mpl page now carries the document's `style`).
- **Check:**
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py -k alpha`;
  - the Paint rebuild, by its one target;
  - the slow drawing suites, alone, with `test_one_meaning.py`'s alpha rows.
- **Seam:**
  - **a table test of `alpha_of`** in `test_plot.py`, one row per case:
    - `#3366FF80` with nothing set: 128/255 for a line;
    - the same with `curves.fill_alpha = 0.6` in the errand: 0.6 for a fill and 128/255 for the line;
    - `#3366FF` with nothing set: 0.25 for a band;
    - `#3366FF80` with a curve style's `alpha = 0.3`: 0.3 for its line; with `curves.alpha = 0.7` in the errand and no style `alpha`: 0.7;
    - a `fill_between` entry's `alpha = 0.1` over everything: 0.1;
  - **three rows of `test_one_meaning.py`**, each drawn by both backends into PNG:
    - a curve in `#3366FF80` on white: a pixel of its line is the blend of `#3366FF` at 0.5 over white, within 3 per channel;
    - the same curve with `fill = "zero"` and `curves.fill_alpha = 0.6` in the errand: a pixel of its fill is the blend at 0.6;
    - the same with no `fill_alpha` set: the blend at 128/255;
    - a curve in `#3366FF` with `alpha = 0.4` in its style: its line's pixel is the blend at 0.4 (`curves.alpha`'s `CHANGED` row covers the style-wide key).
- **Blocked by:** P2.5.
- **Log:**

