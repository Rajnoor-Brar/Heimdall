---
id: live-mpl-backend
summary: The mpl backend drawn from the page document and base.toml; mkhtml's look the default in both backends; one key one meaning; palettes.
affects: plots, plot-backends, plots-style, plots-curves, errand-file
issue: I-162, I-47, I-48, N8
---

# The mpl backend from the page (live)

## Now holds

- One style merge: `plot.style_of(*layers, base=None)` is `src/Apps/Paint/base.toml` with each layer over it, key by key, in Paint's order (the house's `style.toml`, `[plot].root_style`'s file, `[plot.style]`, the figure's style). Every page's `Page.style`, which the mpl backend draws from, is `style_of` of the layers, and equals what `Paint.exe PAGE --dump-style` prints for that page (`test_each_pages_style_is_what_paint_merges`, slow).

- The mpl backend draws from the page document and `Page.style`, with matplotlib's own calls: `page.size` and `page.dpi` (the figure), `page.font`, `page.margins` (the frames' place), `text.*`, `curves.*` (a curve's own colour, line and width, else the palette in turn; `errors` as bars, a band or none), `data.*` (the reference's colour, marker, size and x bars), `axes.*` (ticks inward on every side asked, half-length minor ticks, the titles at their axes' ends), `legend.*` (corner, inset, spacing, symbol and gap), `ratio.*` (heights, gap, Paint's window, ROOT's divisions, decimals). The axes' ranges are Paint's (`transforms.axis_limits`), an axis left to the tool where the page leaves it. The ratio pad's division is YODA's `safeDiv`; the curves are laid on the reference's bins as below.
- mkhtml's look is the default (the developer, 2026-11-23). `base.toml`'s numbers are YODA's `default.mplstyle`'s, each with its source: `page.margins` 0.125, 0.032, 0.066, 0.092; `text.legend` and `text.header` 10; `curves.width` 0.8; `data.marker_size` 2.5; `axes.tick_length` 9; `axes.label_offset` 3.5.
- `curves.lines` (default `["solid", "dashed", "dashdot", "dotted"]`): a curve without its own colour takes the palette's next and this list's style, which moves on each time the palette wraps (mkhtml's `LineProperties`: on its five colours, five curves solid, the sixth dashed; on `distinct`, the default since P4.1, twelve and the thirteenth). A style not in the list is refused. Both backends draw it.
- `curves.x_bars` (default true): a curve's error bars span its bin, in the frame and the ratio pad. Both backends draw it.
- `page.font = "palatino"` is the default (mkhtml's Palatino). mpl draws TeX Gyre Pagella (or the first of P052, Palatino a machine has) for text and math, without LaTeX. Paint refills ROOT's serif slots (`Root.TTFont.13`, `.1`, `.2`, `.3`) with TeX Gyre Pagella before a page in it, and puts ROOT's own back for a page in another font; a PNG is drawn in Pagella, and ROOT lays out every format's text with its widths. ROOT's PDF and EPS writers name only Times, so Paint renames their fonts Palatino and has Ghostscript (`gs`, `-dUseCropBox`) embed the machine's Palatino (URW P052, which gs's Fontmap names); an SVG names `'TeX Gyre Pagella', Palatino, P052, serif`. Without Pagella, or gs, the page keeps Times, with one warning each (`src/Apps/Paint/Font.hh`).
- `legend.position = "auto"` is the default: mkhtml's rule (YODA's `legendDefaults`) over the reference (the data, or the first curve) on the drawn axes, as one of nine places: a corner, `top-center`, `middle-left`, `center`, `middle-right` or `bottom-center` (a void bin is left out). Paint chooses it, when it reads a page's ranges, and writes it into `<PAGE>.ranges.json` and `--dump-ranges` as `"legend"`; mpl draws that place. Neither the nine places nor `auto`'s choice is a key of its own.
- The ratio pad lays each curve on the reference's bins the same way in both backends (Paint's `weighted` and `ratioOf`, mpl's `on_bins`): a reference bin the curve's bins cover exactly is their mean weighted by the inverse of each one's relative variance, `1/(err/y)²` (1 for a bin without an error or at zero), each counted once, its error `sqrt(Σ (w·err)²) / Σ w`; any other bin is void. One curve bin on one reference bin is that bin (the developer chose this over YODA's `rebinTo`, which counts each new bin's first old bin twice). `Paint.exe PAGE --dump-ratio` prints the pad's numbers, `{"ratio": [[…], …], "error": [[…], …]}`. The statistics (`.stats.json`: areas, χ²) stay on Paint's width-weighted `rebinned`, an integral.
- `heimdall:root` (`framework/presets/root.toml`) gives back Paint's look before mkhtml's became the default: the keys of `base.toml` at `0b39f5e` that differ from today's (serif, the old margins, sizes and ticks, `curves.lines = ["solid"]`, `curves.x_bars = false`, `legend.position = "top-right"`). It is named after `heimdall:default` (`[config] presets = ["heimdall:default", "heimdall:root"]`); a config's own `[plot.style]` keys win.
- The ratio pad's y title (`ratio_label`) is centred on its pad in both backends, whatever `axes.titles_at_ends` says of the other titles (the developer, 2026-11-24).
- Text clears the lines (the developer, 2026-11-24). `axes.title_offset`'s y defaults to 0: each pad's y title stands just clear of that pad's own tick labels, the main pad's by its widest ("30000"), the ratio pad's by its digits. Paint uses ROOT's automatic offset (`SetTitleOffset(0)`), and mpl sets half a title's size from the labels. A fixed offset (`heimdall:root` keeps 1.55) is ROOT's as before, and mpl then puts both y titles in one column. `legend.inset` defaults to 12 pt, clear of the 9 pt inward ticks (`heimdall:root` keeps 5). With the ratio pad joined (`ratio.gap = 0`), the main pad's lowest y label is not drawn when it stands within one label's height of the joint, where the ratio's top label is: a linear frame's "0", or "10²" just above a log frame starting at 95. Paint does this in `atJoint` (`Draw.hh`), mpl in `_below_joint`.

- Line widths are points in both backends (round 08 P2.2, I-47). mpl strokes in points. Paint draws a page once for PNG and SVG, with widths in whole pixels at `page.dpi` (an SVG's strokes are in its canvas's pixels), and once for PDF and EPS, with widths in tenths of a point (at most 9.9 pt), which it has ROOT's vector writers draw as points (`gStyle`'s `LineScalePS`, `Look::line` in `Draw.hh`). Before, a PDF stroked 0.75 pt per pixel of the PNG: 0.8 pt drew 2.25 pt at 300 dpi. `tests/integration/test_line_width.py` reads both PDFs' `w` operators.
- `axes.frame_width` (default 0.6 pt, the developer's "slightly lighter", 2026-11-24; mkhtml's is 0.3) strokes the frame, the axis lines and their ticks, in both. ROOT draws an axis line and its ticks at width 1 whatever is set, so Paint hides them (alpha 0) and draws them again over each pad with `TGaxis` at that width (`axesOver`); ROOT's labels and titles stay. `heimdall:root` keeps one pixel at 300 dpi (0.24 pt).
- `legend.position = "best"` is chosen by Paint with the ranges, as `auto` is (`bestLegend`, `main.cc`): of the four named corners, the one whose legend box (its text sizes over the frame the margins leave) covers the fewest drawn points, ties to top-right, then left, then bottom. It goes into `<PAGE>.ranges.json` as `"legend"`, and mpl draws that corner; mpl's own `loc="best"` is gone.
- The top titles (`top_left`, `top_center`, `top_right`) are anchored to the frame in both backends (I-162): Paint once put them past an outside legend's column or the right titles' room.

## No longer holds

- Paint lays a curve on the reference's bins width-weighted, errors in quadrature, for the ratio pad (paint).
- `page.font` is serif, sans or mono; `legend.position`'s default is `top-right` (plots-style).
- The ratio pad's y title follows `axes.titles_at_ends`, at its pad's top (plots-style).
- Paint's PDF and EPS strokes are 0.75 pt per pixel of its PNG, and its axis lines and ticks one pixel; its corner titles sit past an outside legend; mpl places `best` by its own rule (I-47, I-162).
- `axes.title_offset` defaults to `[1.0, 1.55]` and `legend.inset` to `[5.0, 5.0]`; Paint hides only a linear frame's "0" at the joint, and mpl lines its two y titles up in one column (plots-style).
- The mpl backend draws mkhtml's look through rivet's `.plot` reader and the calls of mkhtml's script, honouring only some style keys (`backend.toml`'s `honoured`, `OWN`), and refuses `[plot].root_style` (plot-backends, plots-style).

## Decisions

- **V385** Both backends draw one style, `base.toml` with the layers over it,, and a key means the same in each (`test_one_meaning.py`). A difference left is a tool's signature, not a meaning.
- **V386** mkhtml's look is the default in both backends (the developer, 2026-11-23); `heimdall:root` gives back Paint's look before it.
- **V387** A colour is `#rrggbb`, or `#rrggbbaa` with an alpha, in every key and in both backends; an explicit alpha key wins over a colour's alpha, which wins over `base.toml`'s default. ROOT's names and numbers are gone.
- **V388** A marker is a name from `src/Apps/Paint/markers.toml`, which gives each backend its own form; a ROOT marker number is gone.
- **V389** Every colour drawn is data in `framework/plot/palettes.toml`, read by one loader: the curves' palettes (`distinct` the default, scored for contrast and colour-blindness by `test_palettes.py`), the grid's, the report's and the terminal's. A palette served past its end says so.
- **V390** An axis's scale is `axes.scale.<a>` (linear, log, symlog, logit, or `auto`: the `.plot`'s own flag); `[plot] logx`, `logy` and `logz` are gone. Paint draws the axes ROOT cannot itself.
- **V391** A width is in points in every format of both backends.
- **V392** The ratio pad lays a curve on the reference's bins by the mean weighted by each bin's inverse relative variance, in both backends; the statistics keep their width-weighted integral.

## Stable pages need

- plot-backends: the `mpl` paragraph (`.plot` files, `get_plot_configs`, `backend.toml`) becomes the page-document backend above.
- plots-style, plots, errand-file: wherever they say mpl keeps mkhtml's look or refuses a style key (`grep -rn "mkhtml" docs/stable`).
- paint: `--dump-ratio`; the ratio pad's `weighted` mean; the font slots and the gs step for palatino; `auto` in the ranges.
