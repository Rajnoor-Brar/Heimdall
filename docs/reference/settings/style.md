---
id: settings-style
summary: every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them
code: framework/plot/style/base.toml
generated: true
---

Generated from the code; change it there. `heimdall utils explain <key>` says the same. From `framework/plot/style/base.toml`, which every page starts from: `output.dpi` is `[plot.output] dpi`, a style file's `[output] dpi`. A layer names only what it changes; the runner's keys of the same tables are the plot settings'.

# `output`

[`size`](#size) · [`aspect`](#aspect) · [`background`](#background) · [`dpi`](#dpi) · [`font`](#font)

## `size`

| Type | Default | Acceptable |
|---|---|---|
| list | `[4.67, 4.21]` | — |

Inches: the PDF's page; the PNG is size × dpi pixels. [width, "auto"]: the height follows from aspect.

## `aspect`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

"auto" (size gives the height) | a number: the main frame's height over its width, with size = [width, "auto"]; the page grows by the margins and the ratio pad.

## `background`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#ffffff"` | — |

#rrggbb, #rrggbbaa (translucent) | "none" (a PNG with alpha, a PDF without a fill)

## `dpi`

| Type | Default | Acceptable |
|---|---|---|
| integer | `300` | — |

PNG resolution: 300 → 1400 × 1264 pixels.

## `font`

| Type | Default | Acceptable |
|---|---|---|
| string | `"palatino"` | — |

Palatino (mkhtml's: TeX Gyre Pagella, else P052 or Palatino) | serif (matplotlib's serif, STIX math) | sans (DejaVu Sans) | mono (DejaVu Sans Mono)

## `margins`

[`left`](#left) · [`right`](#right) · [`top`](#top) · [`bottom`](#bottom)

### `left`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.125` | — |

Default.mplstyle figure.subplot.left.

### `right`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.032` | — |

1 − figure.subplot.right (0.968)

### `top`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.066` | — |

1 − figure.subplot.top (0.934)

### `bottom`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.092` | — |

Figure.subplot.bottom.

# `text`

[`title`](#title) · [`labels`](#labels) · [`legend`](#legend) · [`header`](#header) · [`page_title`](#page_title) · [`corner`](#corner) · [`side`](#side)

## `title`

| Type | Default | Acceptable |
|---|---|---|
| number | `10.0` | — |

Axis titles (default.mplstyle axes.labelsize)

## `labels`

| Type | Default | Acceptable |
|---|---|---|
| number | `8.0` | — |

Tick labels (xtick.labelsize, ytick.labelsize)

## `legend`

| Type | Default | Acceptable |
|---|---|---|
| number | `10.0` | — |

Legend entries (legend.fontsize)

## `header`

| Type | Default | Acceptable |
|---|---|---|
| number | `10.0` | — |

The legend's first line: legend.header (legend.fontsize, as mkhtml's title)

## `page_title`

| Type | Default | Acceptable |
|---|---|---|
| number | `12.0` | — |

The top_center title, centred above the frame.

## `corner`

| Type | Default | Acceptable |
|---|---|---|
| number | `9.0` | — |

The top_left and top_right titles, just above the frame's corners.

## `side`

| Type | Default | Acceptable |
|---|---|---|
| number | `9.0` | — |

The right_up, right_middle, right_bottom and right_ratio titles, beside the frame.

# `curves`

[`palette`](#palette) · [`width`](#width) · [`lines`](#lines) · [`x_bars`](#x_bars) · [`errors`](#errors) · [`fill`](#fill) · [`alpha`](#alpha) · [`band_alpha`](#band_alpha) · [`fill_alpha`](#fill_alpha)

## `palette`

| Type | Default | Acceptable |
|---|---|---|
| string | `"distinct"` | — |

A name in framework/plot/palettes.toml (distinct, rainbow, similar, mkhtml, paint), or a list of #rrggbb / #rrggbbaa; served again from the start past its end, said once a page.

## `width`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.8` | — |

Points: the steps and their error bars (lines.linewidth); a PNG's widths are whole pixels.

## `lines`

| Type | Default | Acceptable |
|---|---|---|
| list | `["solid", "dashed", "dashdot", "dotted"]` | — |

A curve without its own line: the next, each time the palette wraps (mkhtml's LineProperties)

## `x_bars`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

A curve's error bars span its bin, as mkhtml's.

## `errors`

| Type | Default | Acceptable |
|---|---|---|
| string | `"bars"` | — |

Bars (at the bin centres) | band | none.

## `fill`

| Type | Default | Acceptable |
|---|---|---|
| string | `"none"` | `none`, `zero`, `axis` |

: a curve's fill, down to y = 0 or to the frame's bottom.

## `alpha`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.9` | — |

0 to 1: a curve's line, bars and markers. Each alpha here counts over a colour's own.

## `band_alpha`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.25` | — |

0 to 1: a band's opacity (errors = "band", an envelope), when its colour has no alpha.

## `fill_alpha`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.25` | — |

0 to 1: a fill's and a curves.between's opacity, when its colour has no alpha. EPS has no transparency: what is not opaque is drawn opaque there; use pdf, png or svg.

# `data`

[`colour`](#colour) · [`marker`](#marker) · [`marker_size`](#marker_size) · [`alpha`](#alpha-1) · [`x_bars`](#x_bars-1)

## `colour`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#000000"` | — |

The reference data.

## `marker`

| Type | Default | Acceptable |
|---|---|---|
| string | `"circle"` | — |

A name from markers.toml (beside this file): circle, square, triangle-up, open-circle, ….

## `marker_size`

| Type | Default | Acceptable |
|---|---|---|
| number | `2.5` | — |

Points (lines.markersize)

## `alpha`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

0 to 1: the points and bars; over data.colour's own alpha only when set above this file.

## `x_bars`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

The bin width as a horizontal bar.

# `axes`

[`tick_length`](#tick_length) · [`ticks_all_sides`](#ticks_all_sides) · [`grid`](#grid) · [`titles_at_ends`](#titles_at_ends) · [`title_pad`](#title_pad) · [`label_offset`](#label_offset) · [`frame_width`](#frame_width) · [`symlog_linear`](#symlog_linear)

## `tick_length`

| Type | Default | Acceptable |
|---|---|---|
| number | `9.0` | — |

Points; minor ticks are half as long (xtick.major.size; mkhtml's minor are 4)

## `ticks_all_sides`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

Ticks on the top and right edges too.

## `grid`

| Type | Default | Acceptable |
|---|---|---|
| string | `"major"` | `none`, `major`, `both` |

: light lines across the frames at the major ticks (both: the minor too)

## `titles_at_ends`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

The x title at the right end, the y title at the top; false centres them.

## `title_pad`

| Type | Default | Acceptable |
|---|---|---|
| list | `[2.0, "auto"]` | — |

X, y: points between an axis title and its tick labels (matplotlib's labelpad); "auto":

## `label_offset`

| Type | Default | Acceptable |
|---|---|---|
| number | `3.5` | — |

Points between an axis and its tick labels (matplotlib's xtick.major.pad)

## `frame_width`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.6` | — |

Points: the frame's lines and its ticks (axes.linewidth, x/ytick.*.width; mkhtml's are 0.3)

## `symlog_linear`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

Symlog's linear region, ± this (matplotlib's linthresh); logarithmic beyond.

## `x`

[`scale`](#scale) · [`ticks`](#ticks) · [`minor`](#minor)

### `scale`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

Auto (the analysis's .plot: LogX) | linear | log | symlog | logit; a heat map's: linear or log.

### `ticks`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

The labelled ticks: "auto" (matplotlib's own) | { count = N }: at most N, a round step apart (1, 2 or 5 × 10^k) | { interval = x }: one every x. Whichever is set last wins (a later layer's, or the later key in one table); "auto" overrides both. A log axis keeps its decades.

### `minor`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

The gaps each labelled step is cut into: N (5: four minor ticks between) | 0: none | "auto": 5 under a count or an interval, matplotlib's own otherwise.

## `y`

[`scale`](#scale-1) · [`ticks`](#ticks-1) · [`minor`](#minor-1) · [`margin`](#margin)

### `scale`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

As axes.x.scale, by the .plot's LogY.

### `ticks`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

As axes.x.ticks.

### `minor`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

As axes.x.minor.

### `margin`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.1` | — |

With axes.y.gutter "native": the room above the largest value (and below a negative smallest), a fraction of it; on a log axis, of the decades' ends.

## `z`

### `scale`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

Auto (the .plot's LogZ) | linear | log.

# `legend`

[`position`](#position) · [`inset`](#inset) · [`spacing`](#spacing) · [`symbol`](#symbol) · [`gap`](#gap) · [`data_marker`](#data_marker)

## `position`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

Auto (mkhtml's rule: where the reference leaves room, a corner or the middle of an edge or the frame) | top-right | top-left | bottom-right | bottom-left | best, or [x, y]: its top-right corner in fractions of the frame (then right-aligned); or outside the frame, which shrinks to make room: out-right | out-left (a column beside it) | out-top | out-bottom (as many columns as fit its width)

## `inset`

| Type | Default | Acceptable |
|---|---|---|
| list | `[12.0, 12.0]` | — |

Points from the frame's corner (x, y), for a named position (clear of the 9 pt ticks); from the frame and the page's edge, outside.

## `spacing`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.2` | — |

Line pitch, × the legend's text size.

## `symbol`

| Type | Default | Acceptable |
|---|---|---|
| number | `16.0` | — |

Points: the width of the "+" beside each entry.

## `gap`

| Type | Default | Acceptable |
|---|---|---|
| number | `5.0` | — |

Points between the "+" and its text.

## `data_marker`

| Type | Default | Acceptable |
|---|---|---|
| string | `"special"` | — |

Special: in a legend of several columns (out-top, out-bottom) the data's entry has a row of its own | common: it flows in the columns with the curves.

# `ratio`

[`heights`](#heights) · [`range`](#range) · [`limits`](#limits) · [`scale`](#scale-3) · [`log_limits`](#log_limits) · [`ticks`](#ticks-2) · [`minor`](#minor-2) · [`decimals`](#decimals) · [`gap`](#gap-1)

## `heights`

| Type | Default | Acceptable |
|---|---|---|
| list | `[2.0, 1.0]` | — |

The main pad to the ratio pad (mkhtml's 6:3)

## `range`

| Type | Default | Acceptable |
|---|---|---|
| list | `[0.5, 1.5]` | — |

Always shown; widened to the ratios drawn ….

## `limits`

| Type | Default | Acceptable |
|---|---|---|
| list | `[0.0, 3.0]` | — |

… but never past these.

## `scale`

| Type | Default | Acceptable |
|---|---|---|
| string | `"linear"` | `linear`, `log` |

: ratios as factors, 0.5 and 2 alike from 1.

## `log_limits`

| Type | Default | Acceptable |
|---|---|---|
| list | `[0.1, 10.0]` | — |

Base.toml's own, set by no style: on a log pad, the end taken for any end of range or limits at or below 0.

## `ticks`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

As axes.x.ticks, for the ratio pad's y ({ count = 12 }: 0.1 apart on ~0.4–1.5)

## `minor`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

As axes.x.minor.

## `decimals`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

Labels 1.0, 1.2, … rather than 1, 1.2, ….

## `gap`

| Type | Default | Acceptable |
|---|---|---|
| number | `4.0` | — |

Points between the main frame and the ratio's: 0 joins them (mkhtml's)

# `heat`

[`map`](#map) · [`whole_bins`](#whole_bins)

## `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"viridis"` | `viridis`, `cividis` |

(matplotlib's own colour maps)

## `whole_bins`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

An explicit x or y range widened to the whole bins holding its ends; false: the ends given.
