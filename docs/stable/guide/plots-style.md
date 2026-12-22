---
id: plots-style
summary: how a page's look is layered and checked, a style file, axes, ticks and grids, the legend, colour by value and colour maps, stats' own look, and seeing the merged style
code: framework/schemas/style/base.toml, framework/plots/plot_style.py, framework/plots/look.py, framework/schemas/look.toml, framework/core/primitives/colormaps.py, framework/painter/scale.py, framework/stats/style.toml
---

# The style

Every page starts from `framework/schemas/style/base.toml`: rivet-mkhtml's look, its numbers YODA's `default.mplstyle`'s, each with its source. One merge, `plot_style.style_of`, gives a page's style, and matplotlib draws from it. Its tables are `[plot]`'s, at the same paths: `output`, `text`, `axes` (with `axes.x`, `axes.y`, `axes.z`), `curves`, `data`, `ratio`, `legend`, `heat`. A key base.toml holds is a look key; the same table's other keys are Heimdall's (`curves.band`, `ratio.show`, `axes.x.range`). Every look key: [style settings](../../reference/settings/style.md). Over base.toml, key by key:

**On this page:** [Colour by value](#colour-by-value) · [The legend](#the-legend) · [Stats' look](#stats-look) · [Outside the frame](#outside-the-frame) · [A page's text](#a-pages-text) · [Checking](#checking)

1. Himinbjorg's `style.toml`: every study on this machine;
2. the work dir's `style.toml`;
3. `[plot].style_file`: a style file beside the errand file;
4. `[plot]`'s own look keys;
5. a set's, then a figure's, for their pages.

Each layer names only what it changes, in base.toml's tables. A style file holds look keys alone, and a `[stats]` table for stats' look ([below](#stats-look)). Every key's kind and choices are in one vocabulary, `framework/schemas/look.toml`; `plots/look.py` checks each layer by it and resolves the layers over the defaults, the last winning. A work dir's `latex.toml` adds its own macros over `framework/schemas/latex.toml`.

```toml
# configs/Demo/talk.toml       (style_file = "talk")
[text]
title  = 12.0             # points
legend = 9.0
[legend]
position = "top-left"     # "auto" (the default: mkhtml's rule, one of nine places), a corner, "best", or [x, y]: its top-right corner, in fractions of the frame
[curves]
errors = "band"           # bars (the default), band or none
band_alpha = 0.25         # every band's opacity
fill = "zero"             # every curve filled down to y = 0 (none, zero, axis); a look may set its own
fill_alpha = 0.25
```

**The default look** (every key and its default: the style settings above):

- **Text** in Palatino (`output.font = "palatino"`): the first of TeX Gyre Pagella, P052 or Palatino the machine has, without LaTeX.
- **Curves:** a curve without its own colour takes the palette's next (`distinct`), and `curves.lines`' next style each time the palette wraps; `curves.x_bars` spans each error bar across its bin. A colour is `#rrggbb` or `#rrggbbaa`; a marker a name from `framework/schemas/style/markers.toml`.
- **Widths** are points in every format (`curves.width` 0.8, `axes.frame_width` 0.6 for the frame, axis lines and ticks).
- **Text clears the lines:** each pad's y title stands `axes.title_pad` points clear of its own tick labels, the main frame's and every pad's in one column; the ratio pad's title is centred on its pad; a tick label on a pad's edge rests inside its pad (`axes.edge_labels`); the legend sits 12 pt in from its corner, clear of the 9 pt ticks; with the pads joined (`ratio.gap = 0`) the main pad's lowest y label is left out when the ratio's top label stands within its height. The top titles are anchored to the frame.
- **The legend's place** is `auto`: mkhtml's rule over the reference on the drawn axes, a corner, a side's middle or the centre. `best` is matplotlib's own choice (`loc="best"`). The engine works out `auto` with the ranges and writes it to `<PAGE>.ranges.json` as `legend`; matplotlib draws that place.

`heimdall:root` (`framework/schemas/presets/root.toml`, after `heimdall:default` in `[file] presets`) gives back Paint's look before mkhtml's: serif, its margins, sizes and ticks, one line style, no x bars, the legend top-right. A config's own look keys win.

**Every colour drawn is data** in `framework/schemas/style/palettes.toml`, read by one loader (`core.primitives.palettes.load`): `[palettes]` (`distinct`, the default: Okabe–Ito's strongest, then Tol's darker, 12; `rainbow`, 12; `similar`, 7, one hue light to dark, for an ordered scan; `mkhtml` and `paint`, rivet-mkhtml's five), `[grid]` (the grid's lines), `[report]` (the report's colours, `#rrggbb` only) and `[terminal]` (the house's states and counts). `tests/core/primitives/test_palettes.py` keeps each palette's contrast on white, its ΔE, and its ΔE under deuteranopia as floors, and finds no colour literal in the code.

**The page and its axes:**

- `output.background` (`"#ffffff"`) fills the page: `"#rrggbbaa"` translucent, `"none"` not at all; the frame and pads are never filled, so it shows through them. A PNG keeps the alpha.
- `output.aspect` (`"auto"`): a number is the main frame's height over its width, with `output.size = [width, "auto"]`, the page as tall as that frame, its margins and a ratio pad need. Either without the other is refused.
- **Ticks:** `axes.x`, `axes.y` and `ratio` each take `ticks`, `"auto"` (matplotlib's own), `{ count = N }` (at most N steps, a round step) or `{ interval = x }`, whichever a layer set last winning; and `minor`, the gaps a step is cut into. A log axis keeps its decades.
- **Grids:** `axes.grid` (`"none"`, `"major"`, `"both"`) is the default of each axis's and the ratio pad's own `grid`; `[axes.grid_look] major` and `minor` give their lines' colour, alpha, width and style. A grid is drawn under the curves and over a heat map's cells, at the ticks drawn. `ratio.unity` draws a line at 1.
- **Special x axes:** a named-bin object is categorical, a tick a bin's name (`axes.x.category_rotation`); an integer object puts value n's bin where `axes.x.integer` says. `axes.x.flow = "arrows"` shows each curve's under- and overflow past the ends. `axes.y.exponent` moves a shared power of ten into the y title.
- `axes.x.scale`, `axes.y.scale`, `axes.z.scale` (`"auto"`: the `.plot`'s own `LogX`, `LogY`, `LogZ`), else `"linear"`, `"log"`, and for x and y `"symlog"` (linear within ± `axes.symlog_linear`, 1.0, base-10 logarithmic past it) or `"logit"` (log10(v / (1 − v)), for values inside (0, 1)). A value outside (0, 1) on logit is not drawn, nor an error bar reaching outside it.

Fills are drawn first, under the data, every band and every line, each per run of finite bins (a voided bin is a gap); the ratio pad has none. In the legend a filled curve shows its line over a box of its fill. **EPS has no transparency:** PostScript draws a band or fill opaque, hiding what is under it, so use pdf, png or svg for pages with bands.

## Colour by value

A page whose curves are each one value of one quantity is coloured by that value once there are more than `curves.colour_by_after` of them (`curves.colour_by = "auto"`); `colour_by = "<quantity>"` always does, `false` never. Each curve takes `curves.colormap` at its value, over the part of it `curves.colormap_range` gives, linear, or logarithmic for numbers above 0 spanning more than a factor 100; words take their places. The curves leave the legend for a colour bar beside the frame.

**A colour map**, at every key that takes one (`curves.colormap`, `heat.map`, stats' maps): a name of [the colour maps](../../reference/colormaps.md) (matplotlib's, Crameri's, Heimdall's), `<name>_r` reversed, or stops, `["#ffffff", {"0.3" = "#fdd49e"}, "#7f0000"]`. A style layer's `[colormaps]` names its own; a name already taken is refused.

**A colour scale's least spread:** `heat.min_spread` and `curves.min_spread` widen a scale narrower than it, an absolute number or a percentage of the larger end (`"1%"`, a factor on a log scale); a scale of equal values is ±10 %. The footer says when a scale was widened.

## The legend

- `legend.header`, `legend.header_gap` and `legend.scale` (all its sizes at once); `legend.quantities` shows the page's fixed quantities, a line each, under the header or in a corner (`legend.quantities_at`); `legend.key` writes the key of a quantity `legend.names` hides.
- **Numbers from the stat set:** `legend.metric` puts a metric's value, `"loss"` (the point's loss on that observable) or `"rank"` (its place on the observable's board) after each entry, read from the stat set the plot set reads ([plots-figures](plots-figures.md)); `legend.flag` marks with ♦ a point the set's ensemble flags. `curves.order = "rank"` lists the curves by that board, and `curves.highlight = N` draws its first N over the rest, which are at half their alpha.

## Stats' look

Stats' drawings (the views and the summary) take their look from `framework/stats/style.toml`: `[colours]`, `[page]` (size, text sizes, resolutions), `[summary]` (density, `map`, `ratio_map`), `[landscape] map` (the duets' loss map), `[scale]` and `[scale.kind.<kind>]` (each kind's colour map and least spread: loss, cost, share, correlation, value), `[parallel]` (`paths`: straight, smooth or field; `field_fan`), `[duet] cell`.

A style file's `[stats]` tables lay over it, then the errand's `[stats] landscape_map` (its default `default`: `[landscape] map`'s) and `[stats.summary] density`. A look is in a drawing's stamp alone: changing one draws again what reads it, and measures nothing. A report's colours are `palettes.toml`'s `[report]` (`scale`, `ratio`).

**Sizes** are `[layout]`'s (`figure_width`, `panel`, `row`, `page`, `page_margin`, `[layout.text]`, `.marker`, `.line`; each with its default in `stats/style.toml`): no form holds a size of its own. `[stats.view.<view>]` sets them for one view (`[stats.view.duet.text] cell = 5`; a declared view takes `[view.metric]`, then its own), and only that view draws again. Text is measured once drawn: a labelled panel keeps `plot_share` of the width, widening to `width_most`, then wrapping (`wrap` lines), shrinking to `text.least`, last cut with … (never inside `$…$`), said in the view's CSV header, as is a text past the figure's edge (`text clipped`).

## Outside the frame

```toml
[plot.legend]
position = "out-right"     # out-right, out-left: a column beside the frame; out-top, out-bottom: as many columns as fit

[plot.ratio]
gap = 6.0                  # points between the main frame and the ratio's (0: joined)
```

The frame keeps its size and the page grows. A long legend beside the frame takes much of a small page, so a wider `output.size` helps.

## A page's text

`titles` (`[plot.titles]`, a set's or a figure's `titles`, laid over slot by slot) holds seven slots, each LaTeX text:

| Slot | Drawn |
|---|---|
| `top_left`, `top_center`, `top_right` | above the frame; `top_center` is the `.plot`'s Title when none sets it |
| `right_up`, `right_middle`, `right_bottom` | read downwards in a column beside the frame's right edge, past an out-right legend, at its top, middle and bottom |
| `right_ratio` | beside the ratio pad's middle; nothing without one |

Their size is `text.side`. A right slot grows the page. A heat map has no right slots: its colour scale is there. A configuration's own `title` (the Run's header) is another key.

## Checking

- `[plot.output] numbers` writes `<page>.numbers.csv`, what each page drew, bin by bin; `--working` (or `working = true`) draws each page again as `<page>.working.<fmt>`, its voids, gutters, statistics' span and alignment marked.

- An unknown key, or a value of another kind, is refused at plan time with the nearest spelling.
- A page document's `[style]` holds the layers over base.toml, as drawn; the documents are in `.cache/<A>/plots/<E>/<R>/<set>/`.
- Denser or sparser ratio ticks: `ratio = { ticks = { count = 12 } }`.
- How matplotlib draws it: [drawing](../internals/plot-backends.md).

