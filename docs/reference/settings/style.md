---
id: settings-style
summary: every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them
code: framework/schemas/style/base.toml
generated: true
---

Generated from the code; change it there. `heimdall utils explain <key>` says the same. From `framework/schemas/style/base.toml`, which every page starts from: `output.dpi` is `[plot.output] dpi`, a style file's `[output] dpi`. A layer names only what it changes; the runner's keys of the same tables are the plot settings'.

# `output`

[`size`](#size) · [`aspect`](#aspect) · [`background`](#background) · [`dpi`](#dpi) · [`font`](#font)

## `size`

| Type | Default | Acceptable |
|---|---|---|
| list | `[4.67, "auto"]` | — |

Inches: the PDF's page; the PNG is size × dpi pixels. [width, "auto"]: the height.

## `aspect`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.8` | — |

"auto" (size gives the height) | a number: the main frame's height over its width, with.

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
| number | `9.0` | — |

Legend entries (legend.fontsize)

## `header`

| Type | Default | Acceptable |
|---|---|---|
| number | `9.0` | — |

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

[`palette`](#palette) · [`width`](#width) · [`lines`](#lines) · [`x_bars`](#x_bars) · [`errors`](#errors) · [`fill`](#fill) · [`fill_style`](#fill_style) · [`hatch_width`](#hatch_width) · [`stack`](#stack) · [`alpha`](#alpha) · [`band_alpha`](#band_alpha) · [`band_style`](#band_style) · [`fill_alpha`](#fill_alpha) · [`colour_by`](#colour_by) · [`colour_by_after`](#colour_by_after) · [`colormap`](#colormap) · [`colormap_range`](#colormap_range) · [`min_spread`](#min_spread) · [`order`](#order) · [`highlight`](#highlight)

## `palette`

| Type | Default | Acceptable |
|---|---|---|
| string | `"distinct"` | — |

A name in framework/schemas/style/palettes.toml (distinct, rainbow, similar, mkhtml, paint), or a list of #rrggbb / #rrggbbaa; served again from the start past its end, said once a page.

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

## `fill_style`

| Type | Default | Acceptable |
|---|---|---|
| string | `"solid"` | — |

How a fill is drawn: solid | outline (its edge alone) | hatch:<pattern>, matplotlib's marks / \ | - + x o O . * (repeated for density: "hatch://"), in the fill's colour | solid+hatch:<pattern> (the fill at fill_alpha, the hatch over it). A curve style's hatch_colour, hatch_alpha and hatch_width are its hatch's own.

## `hatch_width`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

Points: a hatch's lines, in a fill, a curves.between and a band.

## `stack`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

True: each curve drawn as the sum of those before it and itself, in order (a stack; the top is the total, measured and in the ratio); its fill from the curve below.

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

## `band_style`

| Type | Default | Acceptable |
|---|---|---|
| string | `"solid"` | — |

How a band (errors = "band", an envelope, a fit's) is drawn, as fill_style: its solid at band_alpha, its hatch in the curve's colour at its line's alpha.

## `fill_alpha`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.25` | — |

0 to 1: a fill's and a curves.between's opacity, when its colour has no alpha. EPS has no transparency: what is not opaque is drawn opaque there; use pdf, png or svg.

## `colour_by`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

A sweep's curves coloured by its value (round 33): "auto" a page of one quantity's values, more than colour_by_after of them; "<quantity>" always, by that quantity; false the palette.

## `colour_by_after`

| Type | Default | Acceptable |
|---|---|---|
| integer | `8` | — |

"auto" colours a sweep of more curves than this.

## `colormap`

| Type | Default | Acceptable |
|---|---|---|
| string | `"viridis"` | — |

The colours a value takes: a colour map (docs/reference/colormaps.md; _r reversed), or its stops.

## `colormap_range`

| Type | Default | Acceptable |
|---|---|---|
| list | `[0.0, 1.0]` | — |

The part of the colour map a sweep's values spread over, 0 to 1: [0.0, 0.85] leaves out a light end.

## `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

A sweep's colour scale spans at least this: a number, or "<p>%" of its larger end (a factor on a log scale); false: its values' least to greatest.

## `order`

| Type | Default | Acceptable |
|---|---|---|
| string | `"document"` | — |

Document: the curves in their document's order | rank: in their stat set's order on the page's observable (its board's places), the reference first (round 50)

## `highlight`

| Type | Default | Acceptable |
|---|---|---|
| integer | `0` | — |

The first N curves of that board drawn last, at their alpha; the rest at curves.alpha × 0.5; 0 none.

# `data`

[`colour`](#colour) · [`marker`](#marker) · [`marker_size`](#marker_size) · [`alpha`](#alpha-1) · [`x_bars`](#x_bars-1) · [`errors`](#errors-1)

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

## `errors`

| Type | Default | Acceptable |
|---|---|---|
| string | `"split"` | — |

"split": where the data carry a stat source, its part an inner capped bar in the total; "total": one bar.

# `axes`

[`tick_length`](#tick_length) · [`ticks_all_sides`](#ticks_all_sides) · [`grid`](#grid) · [`titles_at_ends`](#titles_at_ends) · [`title_pad`](#title_pad) · [`label_offset`](#label_offset) · [`frame_width`](#frame_width) · [`symlog_linear`](#symlog_linear) · [`edge_labels`](#edge_labels)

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

: light lines across the frames at the major ticks (both: the minor too);.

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

## `edge_labels`

| Type | Default | Acceptable |
|---|---|---|
| string | `"inside"` | — |

A tick label whose tick lies on a pad's edge: inside (it rests on the edge, within its pad: the lowest y label above it, the highest below, the x ends' within the frame) | centred (matplotlib's: across the edge) | drop (a joined ratio pad's: the main pad's label at the joint left out, the ratio pad's top one cut, as before)

## `grid_look`

### `major`

[`colour`](#colour-1) · [`alpha`](#alpha-2) · [`width`](#width-1) · [`style`](#style)

#### `colour`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

A colour; "auto": palettes.toml's [grid] major.

#### `alpha`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

0 (unseen) to 1.

#### `width`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.5` | — |

Points.

#### `style`

| Type | Default | Acceptable |
|---|---|---|
| string | `"solid"` | `solid`, `dashed`, `dotted`, `dashdot` |

### `minor`

[`colour`](#colour-2) · [`alpha`](#alpha-3) · [`width`](#width-2) · [`style`](#style-1)

#### `colour`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

A colour; "auto": palettes.toml's [grid] minor.

#### `alpha`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

As major's.

#### `width`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.5` | — |

As major's.

#### `style`

| Type | Default | Acceptable |
|---|---|---|
| string | `"solid"` | — |

As major's.

## `x`

[`scale`](#scale) · [`ticks`](#ticks) · [`minor`](#minor-1) · [`grid`](#grid-1) · [`integer`](#integer) · [`category_rotation`](#category_rotation) · [`flow`](#flow) · [`flow_max`](#flow_max)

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

### `grid`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | `none`, `major`, `both` |

: the lines across the frames at this axis's ticks; "auto": axes.grid.

### `integer`

| Type | Default | Acceptable |
|---|---|---|
| string | `"centre"` | — |

A discrete integer axis (a BinnedHisto<i>): where value n's bin is drawn, centre [n−½, n+½), left [n, n+1) or right (n−1, n]; drawing only: every bin's width is 1, so its numbers are the same under all three. Ticks sit on integers.

### `category_rotation`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

A categorical axis's names, in degrees; "auto": 0, or 45 where they would collide.

### `flow`

| Type | Default | Acceptable |
|---|---|---|
| string | `"none"` | — |

A histogram's under- and overflow: none | arrows (each curve's count past each end, in its colour) | bins (a hatched half-width bin past each end, its tick "≤ a", "≥ b"); shown only.

### `flow_max`

| Type | Default | Acceptable |
|---|---|---|
| integer | `4` | — |

"arrows": at most this many curves' counts at an end, then "+n more".

## `y`

[`scale`](#scale-1) · [`ticks`](#ticks-1) · [`minor`](#minor-2) · [`grid`](#grid-2) · [`exponent`](#exponent) · [`margin`](#margin)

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

### `grid`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

As axes.x.grid, in the main pad (the ratio pad's: ratio.grid)

### `exponent`

| Type | Default | Acceptable |
|---|---|---|
| string | `"label"` | — |

Labels sharing a power of ten: "label" moves it into the y title ("[×10³]"), "corner" leaves matplotlib's offset text above the axis, "off" writes the numbers whole.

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

[`position`](#position) · [`inset`](#inset) · [`spacing`](#spacing) · [`symbol`](#symbol) · [`gap`](#gap) · [`header_gap`](#header_gap) · [`scale`](#scale-3) · [`quantities`](#quantities) · [`quantities_at`](#quantities_at) · [`data_marker`](#data_marker) · [`key`](#key) · [`key_colour`](#key_colour) · [`flag`](#flag)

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
| number | `12.0` | — |

Points: the width of the "+" beside each entry.

## `gap`

| Type | Default | Acceptable |
|---|---|---|
| number | `5.0` | — |

Points between the "+" and its text.

## `header_gap`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

Points between legend.header's line and the first entry; "auto": as between two entries ((spacing − 1) × the text size)

## `scale`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

The legend's size: text.legend, text.header, symbol, gap and header_gap, each × scale.

## `quantities`

| Type | Default | Acceptable |
|---|---|---|
| string | `"none"` | `none`, `header`, `corner` |

: the page's fixed quantities shown, a line each "name = value" (its swept quantities one on every curve: its page axes', its set's fixed ones), under legend.header's line or in a corner of the frame.

## `quantities_at`

| Type | Default | Acceptable |
|---|---|---|
| string | `"top-left"` | `top-left`, `top-right`, `bottom-left`, `bottom-right` |

: their corner, with quantities = "corner".

## `data_marker`

| Type | Default | Acceptable |
|---|---|---|
| string | `"special"` | — |

Special: in a legend of several columns (out-top, out-bottom) the data's entry has a row of its own | common: it flows in the columns with the curves.

## `key`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

A hidden quantity's key (round 40): legend.names hides a quantity a set's look colours or dashes; after the curves' entries, its label, then an entry per value by its colour or dash.

## `key_colour`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#000000"` | — |

The key's dashes are drawn in this colour.

## `flag`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

♦ after the entry of a point its stat set's ensemble analysis flags (round 50, Z2)

# `ratio`

[`heights`](#heights) · [`range`](#range) · [`limits`](#limits) · [`scale`](#scale-4) · [`log_limits`](#log_limits) · [`ticks`](#ticks-2) · [`minor`](#minor-3) · [`decimals`](#decimals) · [`grid`](#grid-3) · [`unity`](#unity) · [`gap`](#gap-1)

## `heights`

| Type | Default | Acceptable |
|---|---|---|
| list | `[5.0, 2.0]` | — |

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
| list | `[0.001, 10.0]` | — |

Base.toml's own, set by no style: on a log pad, the end taken for any end of range or.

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

## `grid`

| Type | Default | Acceptable |
|---|---|---|
| string | `"auto"` | — |

As axes.x.grid, for the ratio pad's y lines; "auto": axes.grid.

## `unity`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

A line across the ratio pad at 1, in the frame's colour.

## `gap`

| Type | Default | Acceptable |
|---|---|---|
| number | `4.0` | — |

Points between the main frame and the ratio's: 0 joins them (mkhtml's)

# `heat`

[`map`](#map) · [`whole_bins`](#whole_bins) · [`min_spread`](#min_spread-1)

## `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"viridis_r"` | — |

A colour map (docs/reference/colormaps.md; _r reversed), or its stops: ["#fff", {"0.3" = "#f80"}, "#800"].

## `whole_bins`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

An explicit x or y range widened to the whole bins holding its ends; false: the ends given.

## `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

The colour scale spans at least this: a number, or "<p>%" of its larger end (a factor on a log z, where a number is refused); false: the bins' least to greatest.
