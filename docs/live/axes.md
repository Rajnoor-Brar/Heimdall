---
id: live-axes
summary: tick labels on a pad's edge rest inside it; a grid per axis and pad in its own look; categorical and integer x axes
affects: plots-style, plot-backends, plots-curves
issue: none
---

# Axes: edges, grids, categories and integers (live)

## Now holds

- **Edge labels inside their pad** (round 27 P5a.1, the developer's item 1): `axes.edge_labels = "inside" | "centred" | "drop"`, default `"inside"`. A tick label whose tick lies on a pad's edge is aligned into the pad: the lowest y label rests on the bottom edge (`va="bottom"`), the highest hangs from the top (`va="top"`), and the x labels at the ends lean inward (`ha="left"`, `ha="right"`). The ratio pad's labels are kept within the ratio pad the same way. Nothing is dropped, so every page with a joined ratio pad now shows the main pad's lowest label. `"centred"` leaves matplotlib's centring. `"drop"` keeps the earlier look: a joined pad's lowest main label is hidden and the ratio window is cut below the joint.
- **A grid per axis and pad** (round 27 P5a.2, item 5): `axes.x.grid`, `axes.y.grid` and `ratio.grid` each take `none | major | both`, and `"auto"` (their default) uses `axes.grid`. `[axes.grid_look] major` and `minor` each take `{ colour, alpha, width, style }`. `colour = "auto"` is palettes.toml's grid colour, and `style` is solid, dashed, dotted or dashdot. With `ratio.unity = true`, a line at 1 is drawn in the ratio pad, in the frame's colour, under the curves (default false).
- **Categorical x axes** (round 27 P5a.3, item 7):
  - **What is categorical.** A `BinnedHisto<s>` or `BinnedEstimate<s>` loads as a curve with bin i at [i − ½, i + ½] and its names in `Series.categories`. `[plot.axes.x] categories = [...]` names a numeric object's bins in order, and is refused when the count differs.
  - **The drawing.** mpl puts one tick at each bin's centre, labelled with its name, and draws no minor ticks. `axes.x.category_rotation` sets the angle in degrees. Its default, `"auto"`, gives 0, or 45 when neighbouring names would overlap.
  - **What is refused or dropped.** `axes.x.scale = "log"` (or symlog, or logit), `axes.x.range` and `axes.x.gutter` are refused on such an axis. A `.plot` LogX is dropped, with the warning "drawn linear".
  - **Data and numbers.** Data aligns with the first MC curve by name: each name both share sits at the MC's place, a name the MC lacks is dropped ("trimmed"), and no name in common drops the data. Ratios and statistics are per bin, with each bin's width 1.
- **Integer x axes** (round 27 P5a.4, item 8, Q13):
  - **Loading.** A `BinnedHisto<i>` or `BinnedEstimate<i>` loads each value n as one bin, [n − ½, n + ½]. Gaps between values are kept, and the curve's `integer` is set.
  - **Drawing.** `axes.x.integer = "centre" | "left" | "right"` (default `"centre"`) says where value n is drawn: over [n−½, n+½), [n, n+1) or (n−1, n]. The ticks sit on integers (when `axes.x.ticks` is `"auto"`).
  - **Numbers.** This is drawing only: every bin is 1 wide under each rule, so `stats.json` is the same under all three.

## Decisions

- **V497** Round 27's choices: `"centred"` edge labels are matplotlib's own centring, and `"drop"` cuts only a joined pad's joint; `[plot.axes.x] categories` re-indexes a numeric object's bins to i ± ½, so their statistics count each bin as width 1; a `.plot`'s LogX on a categorical page is drawn linear with a warning, not refused; an integer axis shifts the drawn edges by ½ while `stats.json` keeps its bytes; `[axes.grid_look] major` and `minor` are sub-tables of four keys. Gave up: refusing an analysis's own LogX.

## Stable pages need

- `plots-style`: `axes.edge_labels`, `axes.x.grid`, `axes.y.grid`, `ratio.grid`, `[axes.grid_look]`, `ratio.unity`, `axes.x.integer`, `axes.x.category_rotation` (base.toml's keys; `keys.md` is generated).
- `plots-curves` (what a page loads): the discrete axes, `[plot.axes.x] categories`, and alignment by name.
- `plot-backends`: `_below_joint` is used only under `"drop"`.
