# Design plan 26: the stats views' layout, text and spacing

**Status:** approved 2026-12-08: D1, D2, D3, D6 answered as recommended; D4 and D5 stand as recommended (not asked, listed as assumptions to correct). Source: the developer's request of 2026-12-08, against a real study's 10M stat set (`all`) and its older landscape (`focus_pthatmin/landscape/pdf-ptref.pdf`) as the look to reach. Each view was rendered to a PNG in the session's scratchpad and looked at; nothing was written in the work dir.

## What the drawings show (at `d978e3a`)

| View | Seen | Cause in the code |
|---|---|---|
| duet_matrix | panel titles (the fixed values, `a, b, c`) overrun each other and their panels; rows touch | `compose._facets` titles each panel at `look.page.small`, no room between rows (`compose.py:211`); `PANEL = 2.4` in, fixed |
| duet_overview | small triangle of tiny grids in a large square page; cell numbers unreadable; long value names rotated and cramped | `repeat` over pairs, one figure, `WIDTH = 7.2` in (`compose.py:39`); grid text `fontsize=6` hard-coded (`grid.py:83`) |
| duet (per pair) | close to the landscape's shape, but: profile lines take viridis' colours; legends inside each side; the colour scale's span is a few percent; cells not square | `views.toml` `[views.duet]` sides; `lines` form's own colours; `scale.kind.loss.min_spread = "1%"` |
| leaderboard | the labels take ~80 % of the width, the bars a sliver; the legend sits on the top rows; the page clips nothing yet only because the bars are tiny | `bars` form: labels as tick labels at `look.page.body`, the figure 7.2 in wide; legend `upper` (`bars.py:59`) |
| sensitivity | a table of 15 terms × 12 observables at a few pt, the grid squashed to a strip, the set's bar above it a stub; observable names overlapping | `sides` with `grid` main: height from the row count (`ROW = 0.17` in), the long term names on the x axis rotated |
| distribution | 11 step histograms in a 4-wide grid, matplotlib defaults, threshold lines thin | `facets` of `steps`; no style of its own |

The landscape (round 26, plot side) reads well: square cells, filled squares and marker shapes for best/top/ran, black profile lines (solid best, dashed mean, dotted worst), one legend above, a title and a subtitle saying how it was profiled.

## The design

**One layout table, overridable.** Every size a view draws with moves out of the code into `framework/stats/style.toml` `[layout]`, which a style.toml's `[stats]` (Himinbjorg's, then the work dir's) lays over, as every other stats look is: text sizes (`title`, `label`, `tick`, `cell`, `legend`, `note`), the figure's width, a panel's height, gaps (`row_gap`, `column_gap`), a cell's aspect, the gap between a reference bar and its figure. A view may carry its own `[layout.<view>]` over it. Nothing in `plot/figures/forms` names a number of points or inches again (a test reads the forms for literals).

**Text is measured, not guessed.** A label column's width is the widest label's, measured at the figure's size (the summary's typesetter already measures: `typeset.py`); the figure widens to keep the plotting area at least `layout.plot_share` of the width, up to the page; past the page, labels wrap, then shrink to `text.least`, then are cut with an ellipsis, said in the notes. Nothing clips: each figure is checked after drawing (every text's extent inside the figure), and a clipped one is a warning naming the view.

## Per view

- **duet_matrix:** a strip above each row of panels naming the fixed values once (`lepton_process = mix · processtype = resolved`), replacing the per-panel titles; `row_gap` between rows; cells drawn at `duet.aspect` (1 square, >1 wider).
- **duet (per pair):** the landscape's look: square cells at `duet.aspect`, `duet.scale` the grid's size against the text, best/top/ran marks as the landscape's, profile lines black (solid best, dashed mean, dotted worst), one legend above the figure, a title and a "profiled over …" subtitle, `bar_gap` between a side and the grid.
- **duet_overview:** a file per pair, each that per-pair figure (D2), and the overview's one page an index of them.
- **leaderboard:** labels measured; bars at least `plot_share` of the width; the legend above the plot, outside it; the category colours from the scale's own; long names wrapped, not cut.
- **sensitivity:** the grid's cells at a least size so their numbers read (else the numbers go and the colour stays, said); term names wrapped on two lines (`pdf ×` / `ptref`); the set's bar above sized to its own axis; the figure as tall as its rows need, up to the page, then split by observables.
- **distribution:** two looks, `look = "mpl"` (filled steps, light grid) or `"root"` (ROOT's: hollow histogram, ticks inside on all four sides, the statistics box); thresholds dashed and labelled; panels wider (`distribution.aspect`).
- **Every view with a reference bar at an edge** (a colour bar, a side's bars): `bar_gap` between it and the figure.

## Decisions (the gate)

- **D1 Where the sizes live.** Recommended: `style.toml` `[layout]` and `[layout.<view>]`, overridable by a style.toml's `[stats]` (as every stats look); a set's own `[stats.sets.<s>] layout = { … }` over that. Else: a set key only.
- **D2 duet_overview.** Recommended: a file per pair, each the per-pair duet figure in the landscape's look, and the overview a one-page index of them. Else: the overview's one figure kept, only respaced.
- **D3 duet_matrix's fixed values.** Recommended: a text strip above each row naming them once, and `row_gap`. Else: spacing alone.
- **D4 Distribution's looks.** Recommended: both, `look = "mpl"` by default, `"root"` on request. Else: one look.
- **D5 Labels.** Recommended: a figure's labels come from the quantities' labels (`labels.toml`, as plot pages), and a view's own `[layout.<view>] labels = { term = "…" }` names a column or a term; long ones wrap. Else: the column names as now.
- **D6 Order with round 51.** Recommended: this first (round 52), round 51's P2–P4 after it. Else: round 51 first.

## Assumptions

- Only drawings change: no stat set's numbers, no table, no identity. A view's CSV is unchanged.
- The reference is the 10M stat set read in place; the round's tests draw from fixtures in `forge/scratch/`, never a work dir.
- The summary's PDF and the report embed the same files, so they improve with them; the summary's own typesetting is not this plan's.

## Not yet specified

- The ROOT look's exact defaults (fonts: ROOT's Helvetica as matplotlib's nearest; the stats box's lines): settled at the phase by drawing one beside a ROOT canvas the developer names.

## Always / Never

- Always: every number a drawing uses comes from the layout table; every figure checked for clipping after it is drawn.
- Never: a number of points or inches in a form; a view's numbers changed to make it fit.

## Decision log

- 2026-12-08, the gate: D1 `[layout]` in style.toml, overridable; D2 a file per pair and an index; D3 a strip of fixed values and `row_gap`; D6 views first, as round 52, round 51 paused after P1.

## Progress
