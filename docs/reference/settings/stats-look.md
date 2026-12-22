---
id: settings-stats-look
summary: every look key of stats' drawings (the views, landscapes, duets, the summary), nested as the file nests them
code: framework/stats/style.toml
generated: true
---

Generated from the code; change it there. From `framework/stats/style.toml`, which every stats drawing starts from; plot's pages never read it. Laid over it, in order: Himinbjorg's `style.toml`'s `[stats]` tables, then the work dir's (`duet.side_ticks` is such a file's `[stats.duet] side_ticks`), then an errand file's `[stats] landscape_map` and `[stats.summary] density`. A configuration's `style_file` reaches plot's look alone, and one holding `[stats]` is refused. One view's sizes: an errand file's `[stats.view.<view>]` over `[layout]` (`[stats.view.duet.text] cell = 5`). A look is in a drawing's stamp alone: a change draws again, and measures nothing. `heimdall utils explain` does not answer these keys.

# `colours`

[`ink`](#ink) · [`muted`](#muted) · [`gridline`](#gridline) · [`surface`](#surface) · [`series`](#series) · [`accent`](#accent) · [`bar_above`](#bar_above) · [`bar_below`](#bar_below) · [`bar_too_big`](#bar_too_big) · [`bar_wild`](#bar_wild)

## `ink`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#0b0b0b"` | — |

Opaque, #rrggbb.

## `muted`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#52514e"` | — |

Opaque, #rrggbb.

## `gridline`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#e4e3df"` | — |

Opaque, #rrggbb.

## `surface`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#ffffff"` | — |

A figure's and its page's ground: white.

## `series`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#2a78d6"` | — |

A ranking's bars, unless it names its own.

## `accent`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#2a78d6"` | — |

Section numbers, kickers.

## `bar_above`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#2a78d6"` | — |

Opaque, #rrggbb.

## `bar_below`

| Type | Default | Acceptable |
|---|---|---|
| string | `"#e8710a"` | — |

Opaque, #rrggbb.

## `bar_too_big`

| Type | Default | Acceptable |
|---|---|---|
| list | `["#6741d9", "#e0a800"]` | — |

Opaque, #rrggbb.

## `bar_wild`

| Type | Default | Acceptable |
|---|---|---|
| list | `["#e64980", "#d62828"]` | — |

Opaque, #rrggbb.

# `page`

[`size`](#size) · [`body`](#body) · [`small`](#small) · [`dpis`](#dpis)

## `size`

| Type | Default | Acceptable |
|---|---|---|
| list | `[8.27, 11.69]` | — |

Inches, A4 portrait.

## `body`

| Type | Default | Acceptable |
|---|---|---|
| number | `7.0` | — |

Pt: text measured and wrapped by default.

## `small`

| Type | Default | Acceptable |
|---|---|---|
| number | `6.5` | — |

## `dpis`

| Type | Default | Acceptable |
|---|---|---|
| list | `[100, 150]` | — |

Text measured at the figure's own resolution and the PNGs'.

# `layout`

[`figure_width`](#figure_width) · [`panel`](#panel) · [`row`](#row) · [`frame`](#frame) · [`words`](#words) · [`side_ratio`](#side_ratio) · [`print_most`](#print_most) · [`cell_room`](#cell_room) · [`line_width`](#line_width) · [`marker_size`](#marker_size) · [`bar_pad`](#bar_pad) · [`plot_share`](#plot_share) · [`width_most`](#width_most) · [`wrap`](#wrap) · [`page`](#page-1) · [`page_margin`](#page_margin) · [`bar_gap`](#bar_gap) · [`row_gap`](#row_gap)

## `figure_width`

| Type | Default | Acceptable |
|---|---|---|
| number | `5.77` | — |

A figure's width: A4's 8.27 in less two page_margin.

## `panel`

| Type | Default | Acceptable |
|---|---|---|
| number | `2.4` | — |

A panel row's height.

## `row`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.17` | — |

A labelled row's height.

## `frame`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.4` | — |

A labelled panel's axes and titles, beyond its rows.

## `words`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

A panel's words standing on end under it.

## `side_ratio`

| Type | Default | Acceptable |
|---|---|---|
| number | `3.0` | — |

A main panel to a side's, across and down.

## `print_most`

| Type | Default | Acceptable |
|---|---|---|
| integer | `12` | — |

A grid prints its cells' numbers up to this many cells a side.

## `cell_room`

| Type | Default | Acceptable |
|---|---|---|
| list | `[18.0, 8.0]` | — |

Pt: a cell's least width and height for its number printed.

## `line_width`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.2` | — |

Pt: a series' line.

## `marker_size`

| Type | Default | Acceptable |
|---|---|---|
| number | `3.0` | — |

Pt: a series' marker.

## `bar_pad`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.05` | — |

The colour bar's gap from its axes, a fraction of their width.

## `plot_share`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.5` | — |

A labelled panel's plotting area, at least this fraction of the figure's width.

## `width_most`

| Type | Default | Acceptable |
|---|---|---|
| number | `5.77` | — |

The widest a figure grows to keep plot_share: the page's width less its margins.

## `wrap`

| Type | Default | Acceptable |
|---|---|---|
| integer | `3` | — |

A label's lines at most, wrapped on a word boundary, before it shrinks.

## `page`

| Type | Default | Acceptable |
|---|---|---|
| string | `"a4"` | — |

A view PDF's page: a4, letter (the figure top-centred on it, as drawn) or figure (its own size)

## `page_margin`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.25` | — |

In: the sheet's margin around the figure (a figure wider than the sheet less two widens its page)

## `bar_gap`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.08` | — |

Between a main panel and the panels on its sides.

## `row_gap`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.12` | — |

Between a striped figure's rows of panels.

## `text`

[`title`](#title) · [`label`](#label) · [`tick`](#tick) · [`legend`](#legend) · [`note`](#note) · [`least`](#least) · [`cell`](#cell) · [`cell_marked`](#cell_marked) · [`mark`](#mark) · [`figure`](#figure)

### `title`

| Type | Default | Acceptable |
|---|---|---|
| number | `8.0` | — |

A panel's title.

### `label`

| Type | Default | Acceptable |
|---|---|---|
| number | `7.0` | — |

An axis's label.

### `tick`

| Type | Default | Acceptable |
|---|---|---|
| number | `6.5` | — |

An axis's tick labels, a labelled form's row labels.

### `legend`

| Type | Default | Acceptable |
|---|---|---|
| number | `6.5` | — |

A legend's entries.

### `note`

| Type | Default | Acceptable |
|---|---|---|
| number | `6.5` | — |

Words beside a mark, a table's cells.

### `least`

| Type | Default | Acceptable |
|---|---|---|
| number | `5.0` | — |

The smallest a label shrinks to before it is cut.

### `cell`

| Type | Default | Acceptable |
|---|---|---|
| number | `6.0` | — |

A grid cell's number, a column group's name.

### `cell_marked`

| Type | Default | Acceptable |
|---|---|---|
| number | `4.5` | — |

A marked cell's number, at its bottom left.

### `mark`

| Type | Default | Acceptable |
|---|---|---|
| number | `7.0` | — |

A bar's cut mark.

### `figure`

| Type | Default | Acceptable |
|---|---|---|
| number | `14.0` | — |

A tile's own number (a set's headline figures)

## `marker`

[`dot`](#dot) · [`point`](#point) · [`sample`](#sample) · [`node`](#node) · [`tiny`](#tiny) · [`extreme`](#extreme) · [`best`](#best) · [`top_point`](#top_point) · [`vetoed`](#vetoed) · [`flagged`](#flagged)

### `dot`

| Type | Default | Acceptable |
|---|---|---|
| number | `3.5` | — |

A row's dot: intervals (the marginals), dots.

### `point`

| Type | Default | Acceptable |
|---|---|---|
| number | `3.5` | — |

A scatter's point (pareto)

### `sample`

| Type | Default | Acceptable |
|---|---|---|
| number | `2.0` | — |

A sampled point under a contour.

### `node`

| Type | Default | Acceptable |
|---|---|---|
| number | `4.5` | — |

A value's marker on a parallel axis.

### `tiny`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.5` | — |

A profile line's markers.

### `extreme`

| Type | Default | Acceptable |
|---|---|---|
| number | `4.0` | — |

A line's marked least (and greatest) value: the duets' and profiles' sides.

### `best`

| Type | Default | Acceptable |
|---|---|---|
| integer | `12` | — |

The best point's star.

### `top_point`

| Type | Default | Acceptable |
|---|---|---|
| number | `9.5` | — |

A top point's ring.

### `vetoed`

| Type | Default | Acceptable |
|---|---|---|
| number | `3.7` | — |

A vetoed point's cross.

### `flagged`

| Type | Default | Acceptable |
|---|---|---|
| number | `5.5` | — |

A flagged point's diamond.

## `line`

[`bold`](#bold) · [`emphasis`](#emphasis) · [`rule`](#rule) · [`faint`](#faint) · [`seam`](#seam) · [`edge`](#edge)

### `bold`

| Type | Default | Acceptable |
|---|---|---|
| number | `2.2` | — |

A dot's inner range (the marginals' 16–84%)

### `emphasis`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.6` | — |

A marked point's line in parallel.

### `rule`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.8` | — |

A reference, threshold or axis line, a thin range, an error bar, a tree's branches.

### `faint`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.4` | — |

A light grid, a table's guide lines.

### `seam`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.3` | — |

Between a grid's cells.

### `edge`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

A mark's outline.

# `landscape`

## `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"viridis_r"` | — |

The loss's colour map.

# `scale`

## `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

End (a factor on a log scale); false: its values' least to greatest. A kind's own wins.

## `kind`

### `loss`

[`min_spread`](#min_spread-1) · [`map`](#map-1)

#### `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| string | `"1%"` | — |

#### `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"viridis_r"` | — |

Sequential, low bright.

### `cost`

[`min_spread`](#min_spread-2) · [`map`](#map-2)

#### `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.1` | — |

#### `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"viridis_r"` | — |

From 0 (good), bright.

### `share`

[`min_spread`](#min_spread-3) · [`map`](#map-3)

#### `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.05` | — |

#### `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"report_scale"` | — |

0 to 1, light to dark.

### `correlation`

[`min_spread`](#min_spread-4) · [`map`](#map-4)

#### `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

#### `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"vik"` | — |

Diverging about 0.

### `value`

[`min_spread`](#min_spread-5) · [`map`](#map-5)

#### `min_spread`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

#### `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"viridis"` | — |

# `duet`

[`cell`](#cell-1) · [`aspect`](#aspect) · [`mark_scale`](#mark_scale) · [`mark_room`](#mark_room) · [`mark_follow`](#mark_follow) · [`gridlines`](#gridlines) · [`side_pad`](#side_pad) · [`side_min_span`](#side_min_span) · [`side_ticks`](#side_ticks) · [`form`](#form) · [`levels`](#levels) · [`best_lines`](#best_lines)

## `cell`

| Type | Default | Acceptable |
|---|---|---|
| string | `"mean"` | — |

A duet's cell: its stratum's mean, best or worst loss.

## `aspect`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.0` | — |

A duet's cell, its width to its height: 1 square, above 1 wider.

## `mark_scale`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.8` | — |

A duet cell's mark (★ ○), times its area elsewhere.

## `mark_room`

| Type | Default | Acceptable |
|---|---|---|
| number | `60.0` | — |

A cell's narrower side (pt) below which its marks shrink, their width times.

## `mark_follow`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.6` | — |

(side / mark_room) to this power: 1 with the cell, 0 never, between gently.

## `gridlines`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

A light grid on its sides' profiles.

## `side_pad`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.2` | — |

Its sides' loss axis: this share of the loss span added above and below.

## `side_min_span`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.1` | — |

… and a span of at least this share of the largest loss, so mostly flat lines are not squashed.

## `side_ticks`

| Type | Default | Acceptable |
|---|---|---|
| integer | `4` | — |

… with at most this many ticks along it.

## `form`

| Type | Default | Acceptable |
|---|---|---|
| string | `"grid"` | — |

A pair's page: grid (a cell a stratum) or contour (its values' numbers, the plot document's value; a pair without them a grid, said)

## `levels`

| Type | Default | Acceptable |
|---|---|---|
| integer | `12` | — |

A contour's filled bands.

## `best_lines`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

A contour's lines at 1.5× and 2× the best loss.

# `profile`

## `gridlines`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

A light grid.

# `sensitivity`

## `least_share`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.001` | — |

A share printed as "·" below this.

# `distribution`

[`look`](#look) · [`rows`](#rows) · [`columns`](#columns) · [`aspect`](#aspect-1) · [`figure_width`](#figure_width-1) · [`good_line`](#good_line) · [`bad_line`](#bad_line)

## `look`

| Type | Default | Acceptable |
|---|---|---|
| string | `"mpl"` | — |

Its panels: mpl (filled steps, a light grid, ticks out) or root (ROOT's histogram: hollow, ticks in all round, a box of entries, mean and RMS)

## `rows`

| Type | Default | Acceptable |
|---|---|---|
| integer | `2` | — |

Panel rows; 0: `columns` across.

## `columns`

| Type | Default | Acceptable |
|---|---|---|
| integer | `3` | — |

Panels across, when rows is 0.

## `aspect`

| Type | Default | Acceptable |
|---|---|---|
| number | `1.6` | — |

A panel's width to its height.

## `figure_width`

| Type | Default | Acceptable |
|---|---|---|
| number | `12.0` | — |

The figure's width, inches.

## `good_line`

| Type | Default | Acceptable |
|---|---|---|
| string | `"--"` | — |

The good threshold's line style (named once, in the first panel's legend)

## `bad_line`

| Type | Default | Acceptable |
|---|---|---|
| string | `"-"` | — |

The bad threshold's.

# `pareto`

[`pairs`](#pairs) · [`overview`](#overview)

## `pairs`

| Type | Default | Acceptable |
|---|---|---|
| string | `"all"` | — |

A page a pair of categories ("all": the varied ones, by their mean shares), "top" (the two largest shares alone) or [["trend", "normalisation"], …].

## `overview`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

With more than one pair, every pair at once as a triangle, the summary's.

# `consensus`

## `legend_at`

| Type | Default | Acceptable |
|---|---|---|
| string | `"bottom"` | — |

Its curves' names: "bottom" (below the axes) or "inside".

# `parallel`

[`split`](#split) · [`paths`](#paths) · [`field_fan`](#field_fan) · [`box`](#box) · [`nodes_sorted`](#nodes_sorted) · [`loss_inversed`](#loss_inversed) · [`nodes`](#nodes)

## `split`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

Two pages: the lines, then the nodes each named (false: one figure, as nodes says)

## `paths`

| Type | Default | Acceptable |
|---|---|---|
| string | `"field"` | — |

The parallel view's lines: straight, smooth (S-curves) or field (bundles bowed apart)

## `field_fan`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.6` | — |

Field's widest bundle, in the space between two neighbouring values; above 1 past them.

## `box`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

A frame around the axes.

## `nodes_sorted`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

A quantity's values up its axis by their marginal loss (the marginals' order, the best lowest, as the loss axis); false: as their names sort (dr02 below dr16)

## `loss_inversed`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

The loss axis drawn downward, the best on top, and sorted values with it.

## `nodes`

| Type | Default | Acceptable |
|---|---|---|
| string | `"table"` | — |

Where a value is named: "table" (a marker on its axis, the values a row holds in a table to the left) or "axes" (beside its axis)

# `summary`

[`density`](#density) · [`map`](#map-6) · [`ratio_map`](#ratio_map)

## `density`

| Type | Default | Acceptable |
|---|---|---|
| string | `"normal"` | — |

How tightly it is set: compact, dense, normal, roomy, spacious.

## `map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"report_scale"` | — |

Its tables' shades, one hue light to dark (framework/schemas/style/colormaps.toml)

## `ratio_map`

| Type | Default | Acceptable |
|---|---|---|
| string | `"report_ratio"` | — |

A ratio's or a difference's: warm below, its middle 1, dark above.
