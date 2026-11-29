---
id: paint
summary: Paint inside: the order of a page's arithmetic, drawing, heat maps, dumps; what is load-bearing
code: src/Apps/Paint/main.cc, src/Apps/Paint/Page.hh, src/Apps/Paint/Style.hh, src/Apps/Paint/Transform.hh, src/Apps/Paint/Draw.hh
---

# Paint inside

`main.cc` the batch and modes; `Page.hh` the page TOML; `Style.hh` base.toml and the layers; `Transform.hh` void, align, normalise, ranges; `Draw.hh` the canvases. Built to `$HEIMDALL_APPS/Paint.exe`. Plot-only, so rebuilding it reruns nothing.

## A page, in this order

This order is load-bearing.

1. **Load** curves, and `/RAW` entries when `raw` is given.
2. **Void** bins across the page: `void_empty` (zero in every curve), `min_entries` (fewer raw entries in any curve). Only when curves share one binning; otherwise a warning.
3. **Align** the data to the first curve's bins: its longest run whose edges are all MC edges. Otherwise dropped with a warning.
4. **Normalise:** with `normalise = "area"`, every curve and the data to unit area, Σ value × width over bins drawn.
5. **x range:** auto-range or the full range, then `x_gutter`: the span statistics are taken over. Then `x_range`'s explicit ends, which only show.
6. **y range:** `(1 + y_gutter) ×` the largest drawn value within x. On a log axis, that fraction of the decades shown. With no gutter, ROOT's own choice for one histogram holding every value (`THistPainter`). `y_range`'s explicit ends follow. An axis with an explicit end is refused (`Kit::Config`) when the ends leave no increasing range, or the minimum is ≤ 0 on a log axis; one without is never checked, so an empty log-y page still draws.
7. **Draw:**
   - **Fills,** under all else: each filled curve's steps closed down to `zero` or the frame's bottom (`axis`), per run of finite bins, in its fill colour at its alpha (on a log axis a bin below the base fills nothing); then each `[[fill_between]]`'s shading between two curves, in the ratio pad too, divided by the reference.
   - **MC:** steps per run of non-void bins (a voided bin is a gap), with error bars at bin centres, or a band, or none. With `markers`, a marker per bin. A band is the members' envelope, shaded in the curve's colour.
   - **Overflow marks** (`overflowMarks`): for a numeric `y_range` end, each bin past it gets a line in the curve's pen at 0.6 width, 2 px outside the frame edge. Curves past one end in one bin split its width, nearest first. With no room beyond the edge, the mark goes 2 px inside, as the default `ratio.gap = 0` always does. A value ≤ 0 on a log axis, and the data, get none. mpl draws the same (`_overflow_marks`).
   - **Data:** points with x bars, under the MC.
   - **Legend:** a "+" per entry, header first, data first. A curve with every bin voided is "(no entries)".
   - **Titles:** `[page.titles]`'s seven slots: three above the frame; the right ones turned 270° in a column past the frame and an out-right legend, the right margin growing by it, so a page without them is unchanged. A heat map's right slots are refused.
   - **Ratio pad:** each curve over the data, or over the first curve, on the reference's bins (`weighted`, `ratioOf`; mpl's `on_bins` alike): a reference bin the curve's bins cover exactly is their mean weighted by each one's inverse relative variance, `1/(err/y)²` (1 for a bin without an error or at zero), its error `sqrt(Σ (w·err)²) / Σ w`; one curve bin on one reference bin is that bin; any other bin is void. The division is YODA's `safeDiv`. The statistics (`.stats.json`) keep the width-weighted `rebinned`, an integral. Range at least `ratio.range`, widened to ratios within `ratio.limits`. Labels at the pads' joint are dropped.
8. **Save** each format. The PDF page is `output.size`; the PNG size × dpi. A page is drawn once for PNG and SVG, widths in whole pixels at `output.dpi`, and once for PDF and EPS, widths in tenths of a point (at most 9.9 pt) that ROOT's vector writers draw as points (`LineScalePS`, `Look::line`). ROOT draws an axis line and its ticks at width 1 whatever is set, so they are hidden and drawn again over each pad with `TGaxis` at `axes.frame_width` (`axesOver`). At a joined ratio pad the main pad's lowest y label is left out near the joint (`atJoint`).

**Colours and scales.** A drawn thing's alpha is `alphaOf`'s (`Style::sets`, ROOT's `GetColorTransparent`), by the rule in [plots-curves](../guide/plots-curves.md). ROOT writes its PNGs RGB only, so for a background not opaque Paint draws the page on white and on black and writes an RGBA PNG itself (libpng): each pixel's alpha is what the two differ by. `output.aspect` is `Style::fitHeight`. A symlog or logit axis is drawn by transforming what is drawn (`Transform.hh`'s `Scale`, `scaled`; each error end transformed, `Series::errUp`) with Paint's own ticks and labels (`ticksOf`, `tickLabel`, `scaledAxis`); ROOT's labels on it are hidden, not removed, so the title keeps its place. A logit axis's open ends are Paint's, halfway from the nearest value to 0 or 1, handed to mpl. The grid's majors are ROOT's, its minors Paint's own lines (`minorTicks`). Palettes (`paletteNamed`) and markers (`markerStyle`) are read from `framework/plot/palettes.toml` and `markers.toml`, as the runner and mpl read them; a palette served past its end is a warning the runner passes on.

**Fonts.** For a page in `palatino` Paint refills ROOT's serif slots (`Root.TTFont.13`, `.1`, `.2`, `.3`) with TeX Gyre Pagella, and puts ROOT's own back for a page in another font. ROOT's PDF and EPS writers name only Times, so Paint renames their fonts Palatino and has `gs` (`-dUseCropBox`) embed the machine's (URW P052); an SVG names `'TeX Gyre Pagella', Palatino, P052, serif`. Without Pagella, or gs, a warning each and Times (`Font.hh`).

## A heat map page

`heatmap = true` draws one 2D object: a `TH2D` from App_yd2rt, `COLZ`, in `heat.map` (`kViridis` or `kCividis`), with a z scale (`z_label`, `axes.z.scale`). The 1D pages' frame, titles and sizes; no ratio, data or voiding. Its ranges are its own figure's alone (`page_settings(own_ranges=True)`), checked first (`heatmapRefusal`), then kept within it and set with `SetRangeUser`, which widens each end to its bin's edge.

## Dumps

- `--dump-ranges` prints steps 1–6 as JSON and draws nothing: `x`, `y`, `largest`, `voided`, `data_bins`, `data_x`, `x_tool`, `y_tool`. This is how the arithmetic is tested. `--ranges` writes the same beside each page.
- `--dump-ratio` prints the ratio pad's numbers, `{"ratio": [[…], …], "error": [[…], …]}`.
- `--dump-style` prints the merged style as TOML.
- With the ranges Paint chooses the legend's place for `auto` (mkhtml's rule, one of nine places) and `best` (`bestLegend`: the named corner covering the fewest drawn points, ties top-right, then left, then bottom), written as `"legend"` in the ranges, which mpl draws.

## The style

`base.toml`, found under `$HEIMDALL` (else, on Linux, from Paint's own folder), with the page's `[style]` merged over it. An unknown key, or a value of another kind, is an error.

The command line, the page TOML and what it accepts: `Paint.exe --help` and [plots-style](../guide/plots-style.md).
