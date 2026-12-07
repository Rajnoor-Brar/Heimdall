---
id: live-legend
summary: the legend's header gap and scale; fill styles; a stack of curves; the fixed quantities shown; which varied quantities an entry names; a hidden quantity's key
affects: plots-style, plot-backends, plots-curves, plots-sets
issue: none
---

# The legend, fills and stacks (live)

## Now holds

- **The header's own gap** (round 28 P5b.1, item 10): `legend.header_gap`, in points, is the space between `legend.header`'s line and the first entry, in the frame and outside it. It is set on the legend's own packer (matplotlib's `_legend_box.sep`), not a box of Heimdall's. Its default, `"auto"`, keeps matplotlib's gap, the same as between two entries, so no page changes until it is set.
- **The legend's scale** (round 28 P5b.2, item 2, Q14): `legend.scale` (default 1) multiplies the legend's sizes: `text.legend`, `text.header`, `legend.symbol`, `legend.gap` and `legend.header_gap`. `legend.spacing` is a multiple of the text size, so it follows. Scale 2 doubles each.
- **Fill styles** (round 28 P5b.3, item 2, Q14): `curves.fill_style`, or a curve look's `fill_style`, says how a fill is drawn:
  - `"solid"` (the default) fills as before;
  - `"outline"` draws the fill's edge alone;
  - `"hatch:<pattern>"` draws matplotlib's marks (`/ \ | - + x o O . *`, repeated for density) in the fill's colour (3.11's `hatchcolor`).

  An outline's or a hatch's lines are drawn at the curve's line alpha. The legend box is drawn the same way as the fill.
- **A stack** (round 28 P5b.3): `curves.stack = true` makes the engine draw each curve as the sum of the curves up to it, in order. Errors add in quadrature. The top curve is the total, and it is what is measured and drawn in the ratio pad. A stack is refused when its curves differ in binning, or when it has a band. Each stacked curve's fill starts at the curve below it, bin by bin. `method["stack"]` records the choice.
- **The fixed quantities shown** (round 28 P5b.4, item 9): `legend.quantities = "none" | "header" | "corner"` (default `"none"`).
  - **Which lines.** A line is written for each swept quantity whose value is the same on every curve of the page: its page axes, and its set's fixed quantities. Each line reads `name = value label`, in the errand's quantity order. A quantity with one value in the whole errand is left out.
  - **Where.** `"header"` puts the lines under `legend.header`'s line. `"corner"` puts them in the frame's corner `legend.quantities_at` (default `"top-left"`), `legend.inset` points in.
  - **The page document.** The lines are written there (`page.quantities`) only when they are shown.
- **Which varied quantities an entry names** (round 40): `legend.names`, an errand page key (in `[plot.legend]`, a set's own `legend`, a figure's; never a style file).
  - `"auto"` (the default): every quantity that differs among the page's curves, as before.
  - A list, `["E_e", "Q2_min"]`: only those, in that order, where they differ on the page. On a page where nothing differs (one curve), those named.
  - `{ hide = ["pdf"] }`: every one that differs but these.
  - `[]`, or a list or hide that leaves nothing: blank entries. A curve's own label (a merge's, a compared configuration's) stays.
  - A name matches an entangled group holding it. A derived axis named is shown when it varies; hiding a source hides its derived axes.
  - A name that is no quantity of the run (nor a derived axis) is refused at check, naming `legend.names`, with `did_you_mean`.
  - Text only: each curve keeps its colour and line. `--plan`'s lines still name every group.
- **The key of a hidden quantity** (round 40): when `legend.names` hides a quantity that a set's look colours or dashes (its `look`, or the automatic one: `Cell.roles`), the legend gets, after the curves' entries and before the fits', a line with the quantity's label, then an entry per value in curve order, drawn in that value's colour (solid), or with its dash in `legend.key_colour` (default `#000000`). The page's document holds it as `page.legend_key`.
  - Only a set's look roles: a value's own style (`[quantities.<q>]` points' `style`, `[plot.looks]`) gets none, nor a page with a band.
  - `legend.key = false` (a look in `base.toml`) drops it.
- **Entries that read alike:** when `legend.names` leaves two curves of a page the same entry and only quantities with no look (no role of the set, no style of their own) tell them apart, the plot stage says so, once per set and quantity: `set <s>: on <batch>, <a> and <b> read alike in the legend (legend.names hides <q>, which has no look): give <q> a look, or name it`.

## Decisions

- **V498** Round 28's choices: the header's gap is set on matplotlib's own legend packer (`legend._legend_box.sep`, a private attribute of matplotlib 3.11.2), so the legend stays one Legend; `legend.scale` scales its fonts, symbol and gaps but not `legend.inset`; an outline's and a hatch's lines take `curves.alpha`; a stack with a band is refused; "the page's fixed quantities" are the swept quantities with one value on every curve of the page, the study's constants left out. Gave up: a packer of Heimdall's own.

- **V537** `legend.names` is an errand page key, not a look: it is decided before drawing, beside `legend.header` and `legend.metric`, layered by `plot_style.chosen`. It is applied in `plot_pages._cells`' last loop (`sweep_sets.legend_groups`), the one place the plot_points and the sets' batches both pass, and changes only the text: a curve's look keeps the groups that tell the curves apart. `[]` gives blank entries, never the Run's name; so does a list or hide that leaves nothing on a page.
- **V538** The key of a hidden quantity is drawn only for a set's look roles (`Cell.roles`): a title line, the quantity's label, then an entry per value with its dash or colour. `legend.key` and `legend.key_colour` are looks in `base.toml`; the page document carries the key only when `legend.key` is true, and the backend honours it too. A quantity counts as having a look when the set gives it a role or it has styles of its own; the "read alike" line is said only when every quantity telling two curves apart has none.

## Stable pages need

- `plots-style`: `legend.key`, `legend.key_colour` (V538); `legend.header_gap`, `legend.scale`, `legend.quantities`, `legend.quantities_at`, `curves.fill_style`, `curves.stack`.
- `plots-curves`: a curve look's `fill_style`; a stack's numbers.
- `plot-backends`: the header gap on matplotlib's legend packer.
- `plots-sets`: `legend.names`, per set and in `[plot.legend]` (V537); the key of a hidden quantity and the "read alike" line (V538).
