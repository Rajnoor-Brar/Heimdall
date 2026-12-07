---
id: live-mpl-native
summary: matplotlib in its own terms: no pyplot, a figure of its own per page; one tick grammar for every axis; the ROOT-worded keys renamed
affects: plot-backends, plots-summary, plots-style
issue: none
---

# matplotlib's own terms (live)

## Now holds

- **No pyplot** (round 25 P4.2): a page is drawn on a `matplotlib.figure.Figure` with its own Agg canvas (`mpl/backend.new_figure`), its rcParams set inside an `rc_context` from defaults; a statistics bar page likewise (`bars_page.page_figure`, round 26; the bar pages end in round 50, [bars-end](bars-end.md)). Nothing global is made or closed, and `tests/runner/test_mpl_drawing.py` refuses a `matplotlib.pyplot` import in `plot/mpl/` or the bar graphs' and summary's files. The pages' bytes are as before (the copy: 984 pages, the bar graphs' 492 PNGs).
- **The pool's bound is tested** (P4.1, built in round 24, V469): under an affinity of two cores and `[plot] workers` 4, three pages start two workers.
- **One tick grammar for every axis** (P4.4, the developer's word mid-round): `axes.x`, `axes.y` and the ratio pad each take `ticks` and `minor`.
  - `ticks`: `"auto"` (matplotlib's own, the default on every axis, the ratio pad's included), `{ count = N }` (at most N steps across the range, the step rounded to 1, 2 or 5 times a power of ten) or `{ interval = x }` (a tick every x; at most 99 over the range, else the page fails and says so). A log axis keeps its decades.
  - Whichever of `count` and `interval` is set last wins: a later layer's `ticks` replaces the one below whole (style layers and page keys alike), and in one table the key written last wins; `"auto"` overrides both. A bare number is refused, with `{ count = N }` as the hint.
  - `minor`: the gaps a step is cut into; `0` or `1` none, `"auto"` 5 under a table and matplotlib's own under `"auto"`.
  - `ratio.divisions` (ROOT's 512) is gone. The ratio pad's ticks are matplotlib's own by default now (visible); the ROOT preset sets `{ count = 12 }`, `minor = 5`, ROOT's look.
- **One hierarchy of layers** (the developer's word): `backend.LAYER`, bottom to top: a heat map's cells, the grid, `curves.fill`, `curves.between`, the curves (each later one over the earlier, all inside their band however many), the data, the frame (its lines, ticks, tick labels and axis titles), the legend. Before, the ticks lay under the curves, the frame's lines under them too, and a sixteenth curve over the data.
- **The grid** is drawn by its own artist at the grid's layer, at the ticks the axis has when the page is drawn; matplotlib's gridlines, drawn with their ticks, could cross the other axis's tick marks, and over a heat map's cells tied with the frame's lines. Every page's pixels changed with it.
- **Renamed in matplotlib's terms** (P4.4): `axes.title_offset` → `axes.title_pad = [x, y]`, points between the tick labels and the title, either `"auto"` (default `[2.0, "auto"]`; the ROOT preset `[2.0, 7.5]`). The old keys are refused as unknown keys.
- **Opt-in looks** (P4.4), defaults drawing as before: `axes.y.margin` (default 0.1, the share of the y range left above the highest point, and below the lowest on a log axis) and `heat.whole_bins` (default true: the map's range widened to whole bins; false: exactly the range given, recorded in the method record).
- Until the tick tables and the grid, the copy's pages were byte-identical to before (984 pages); with them, every page changed.
- **The analysis's own title top-left** (the developer's word, 2026-12-02): `[plot.titles] native` (a slot, or `"none"`; default `"top_left"`; `"native"` is mkhtml's `top_center`) places the text the analysis gives a histogram: its `.plot` Title, else its LegendTitle, which then leaves the legend. Configured text wins: a slot a layer sets keeps its text, and a set `legend.header` keeps the legend's line; a LegendTitle not placed stays in the legend. A heat map leaves it out of a right slot. Before, the Title went to `top_center` and the LegendTitle to the legend's first line.
- **A log ratio pad** (the developer's word, 2026-12-02): `ratio.scale = "linear" | "log"`. On log, ratios read as factors (0.5 and 2 alike from 1): the window widens as factors, (r − err) / 1.1 below (r / 1.1 where r − err is not above 0) and 1.1 × (r + err) above, from ratios above 0; ticks at 1, 2 and 5 a decade, labelled as numbers (0.2, 0.5, 1, 2).
- **`ratio.log_limits`** (default `[0.1, 10.0]`), base.toml's own: no style sets it (refused, `plot_style.BASE_ONLY`). On a log pad, any end of `ratio.range` or `ratio.limits` at or below 0 takes its end, so the default `limits = [0.0, 3.0]` floors a log pad at 0.1.
- **`legend.data_marker`** (the developer's word, 2026-12-02): `"special"` (default) gives the data's entry a row of its own in a legend of several columns (out-top, out-bottom), blanks beside it and the curves in the columns below; `"common"` lets it flow with the curves, as before. One column: no difference.
- **Fonts embedded, not Type 3** (P4.5): `pdf.fonttype` and `ps.fonttype` 42 for a page and a bar graph. Pagella is OpenType with CFF outlines, so `pdffonts` names it `CID Type 0C (OT)` and poppler warns of a mismatch; every reader tried draws it. Every PDF's bytes changed once; PNGs did not.
- **A drawing's PDF and SVG are undated** (P4.5): no `CreationDate`, an SVG's ids from a fixed salt, so a drawing made twice from the same rows is the same bytes, as a page is (P4.5 named the bar graphs, gone in round 50).

## Decisions

- **V490** A page and a bar graph are drawn on a fresh `Figure` of their own (round 25 P4.3): making it and its axes is about 3 % of a page's 1.1 s (measured on the copy's `best` set). Gave up: one reused canvas per worker.
- **V491** Round 25's open questions at their defaults (the developer's "do not pause", 2026-12-02): `legend.data_marker = "special"`, fonts embedded under `pdf.fonttype = 42`, the native title from `Title`, else `LegendTitle`. Gave up: Type 3 fonts, which avoid poppler's font warning and the stats stage's 37 s (Notes).

## Stable pages need

- `plot-backends`: the drawer makes its own figures; no pyplot. Its layers, `LAYER`, bottom to top. Fonts embedded under `fonttype` 42; the bar graphs undated too.
- `plots-sets` or `plots-style` (wherever titles are told): `titles.native`, the analysis's title top-left, its LegendTitle out of the legend.
- `plots-style`: `legend.data_marker`; `ratio.scale` (log), `ratio.log_limits` (base.toml's own); the tick grammar (`ticks` "auto" or `{ count, interval }`, set last wins; `minor`; for x, y and the ratio), the grid under the frame and axes, `title_pad`, `axes.y.margin`, `heat.whole_bins`; no `divisions`, no `title_offset`.
