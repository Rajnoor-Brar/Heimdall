---
id: live-view-layout
summary: the stats views' sizes, text, markers and lines as look keys, [stats.layout] and a view's own [stats.view.<view>] in a house style.toml; round 52 (P1–P5 done)
affects: plots-style, stats-views
issue: none
code: framework/stats/style.toml, framework/plot/figures/forms/compose.py, framework/plot/figures/views.py
---

# The views' layout (live)

## Now holds

- **`[layout]` in stats' look** (`framework/stats/style.toml`), overridden by a house style.toml's `[stats.layout]`, each key checked by `schema/look.toml [keys.stats]`:

| key | default | what it moves |
|---|---|---|
| `figure_width` | 5.77 in | a figure's width: A4's 8.27 in less two `page_margin` (the developer's A4) |
| `panel` | 2.4 in | a panel's height in a composition |
| `row` | 0.17 in | a labelled row's height (bars, intervals, dots, grid, table) |
| `frame` | 1.4 in | a labelled form's room above and below its rows |
| `words` | 1.0 in | a text-only figure's height |
| `side_ratio` | 3.0 | a `sides` composition's main panel against each side |
| `print_most` | 12 | the most rows or columns a grid prints its numbers in |
| `cell_room` | [18, 8] pt | the least width and height a grid cell needs to print its number |
| `line_width`, `marker_size` | 1.2, 3.0 pt | the lines', steps' and dots' strokes |
| `bar_pad` | 0.05 | the space between a colour bar and its panel, a share of the axes |
| `plot_share` | 0.5 | a labelled panel's plotting area, at least this share of the figure's width |
| `width_most` | 5.77 in | the widest a figure grows to keep `plot_share` (the page less its margins) |
| `wrap` | 3 | a row label's lines at most, broken at words, before it shrinks |
| `page` | `"a4"` | a view PDF's page: `a4`, `letter` (the figure top-centred on the sheet as drawn, a larger figure's page larger) or `figure` (the figure's own size); the PNGs stay the figure's size |
| `page_margin` | 1.25 in | the sheet's margin around a view PDF's figure |
| `text.cell_marked` | 4.5 pt | a marked grid cell's number, at the cell's bottom left |
| `bar_gap` | 0.08 in | between a `sides` composition's main panel and its sides |
| `row_gap` | 0.12 in | between a striped figure's rows of panels |
| `text.title`, `text.label`, `text.tick` | 8, 7, 6.5 pt | a panel's title, an axis's label, tick and row labels |
| `text.legend`, `text.note` | 6.5, 6.5 pt | a legend's entries; words beside marks, a table's cells |
| `text.least` | 5 pt | the smallest a row label shrinks to before it is cut |
| `text.cell`, `text.mark` | 6, 7 pt | a grid cell's number, a bar's mark |
| `text.figure` | 14 pt | a tile's own number |
| `marker.dot`, `marker.point`, `marker.sample` | 3.5, 3.5, 2 pt | a row's dot (intervals, dots), a scatter's point, a sample under a contour; a marker's width across (a scatter's area its square) |
| `marker.node`, `marker.tiny`, `marker.extreme` | 4.5, 1.5, 4 pt | a value on a parallel axis; a profile line's markers; a line's marked least (and greatest) value |
| `marker.best`, `marker.top_point`, `marker.vetoed`, `marker.flagged` | 14.8, 9.5, 3.7, 5.5 pt | the marks: ★, ○, ×, ◇ |
| `line.bold`, `line.emphasis`, `line.rule` | 2.2, 1.6, 0.8 pt | an inner range; a marked point's line in parallel; a reference, threshold, axis or tree line, a thin range, an error bar |
| `line.faint`, `line.seam`, `line.edge` | 0.4, 0.3, 1 pt | a light grid and guide lines; between a grid's cells; a mark's outline |

- **Every size is a key** (the developer's, 2026-12-09): a form holds no text, marker or line size of its own (`test_forms`' `test_no_form_holds_a_size_of_its_own`).
- **A view's own sizes** (`[view.<view>]`, the developer's, 2026-12-09): any of `[layout]`'s keys for one view, over `[layout]`, e.g. `[view.duet.text] cell = 5` or `[view.pareto.marker] point = 4` in a house style.toml's `[stats]`; a declared view (`metric:<m>:<q>`) takes its family's (`[view.metric]`) then its own. The view must be of the catalogue and each key `[layout]`'s (`runner.look.layout_of`); only that view's stamp moves, so it alone is drawn again (and the summary setting it).
- **Text measured, nothing clipped** (`plot/figures/forms/fit.py`): every text of a view takes its size from `[layout.text]`. Once a figure is drawn, a labelled panel (row labels that are words) keeps `plot_share` of its width: the figure widens up to `width_most`; then its labels wrap on words (`wrap` lines, the figure taller by `row` a line added, so rows never overlap), shrink to `text.least`, and last are cut with "…" (never inside a `$…$` formula: the cut drops a half formula whole), said in the CSV header (`N label(s) cut …`). Then every drawn text is checked against the figure's edges: one past it is `<view>: text clipped: "<text>"` in the view's CSV header, said once by the stats stage.
- **A key redraws only its views:** `[layout]` is in every view's stamp (`views.WHOLE`), so a change to it redraws them all; P1's defaults drew what the constants drew, byte for byte; P2's text sizes and fitting change every view.

- **One file a view, many pages** (the developer's, 2026-12-08): a view of several pages writes one `<view>.pdf` holding every page, a PNG a page (`<item>[-<page>].png`, for the web page and the report) and one `<view>.csv`, a `page` column first naming each row's page when there are several. File names have dashes where view and item names have colons. One drawing job a view (`<set>:view:<view>:<view>`); the summary's PDF sets each page from the view's PDF (`\includegraphics[page=N]`); the CSV's first header line names the pages in order (`# pages: ["<page>", …]`), by which a report shows each page from the view's one PDF, copied once a section (`<first page>_<view>.pdf`), and the page's PNG on index.html.
- **Duet** (`[duet]`): a pair a page, titled `<q> × <r>`, its subtitle what a cell and a side are, one legend above the top side; the sides' profiles in ink (`lines`' `ink`: best solid, mean dashed, worst dotted), each line bare but for a marker at its lowest value (`mark_least`, the developer's), a light grid behind them (`gridlines = true`, the developer's, 2026-12-09); its cells `aspect` wide to their height (1, square); `bar_gap` between the grid and its sides; the marks (★ ○) named right of the top side. With three quantities or more varied, **`views/duet/overview.pdf`** (+ `.png`): every pair's grid small, as a triangle, one colour scale, every panel's cells one size at `[duet] aspect`, the marks named in the empty top right; the summary's. `duet_overview` is no longer a view.
- **Marked cells** (`grid`'s `mark_cells`): a cell holding a mark (★ ○) prints its number small (`text.cell_marked`) at its bottom left; the duets' marks at `[duet] mark_scale` (0.8) of their area elsewhere, smaller in a cell narrower than `mark_room` (60 pt): their width times (side / mark_room)^`mark_follow` (0.6). A top point's ring sits `top_inset` (0.27) of its cell in from the top left, the best's cell as it was. The pair, overview and matrix alike (`views.cell_rules`). The overview names only its left column's y and its bottom row's x.
- **Marginals:** one legend above naming each part: the matched effect's dot and ± 1 s.e. bar, the median rank's dot, the 16–84% (bold) and best-to-worst (thin) ranks, and the star (its quantity's best value); the side's rows keep the main's, its section names the main's alone (`intervals`' `headers`, `legend`).
- **Profile** (`[profile]`): lines in ink, best solid, mean dashed, worst dotted, each marker small but at the line's least and greatest loss (`lines`' `mark_ends`); `gridlines = true`.
- **Contour** (the `contour` form; no shipped view draws one yet): its axes leave half the widest mark's width and its outline beyond the outer samples on every side, so a mark on an edge or a corner is drawn whole (the developer's, 2026-12-09).
- **Consensus** (`[consensus]`): its curves named in the figure's own row under the axes, three across, one a line when a name is long past 40 characters (`legend_at = "bottom"`, the developer's, `steps`' `legend`); `"inside"`, in the axes as before.
- **Pareto** (`[pareto]`, the developer's, 2026-12-09): a page a pair of categories (`pairs = "all"`: those that vary over the points, by their mean shares, a constant one left out and said; `"top"`, the two largest alone; or `[[a, b], …]`), each the web page's; with `overview = true` and three categories or more, **`views/pareto/overview.pdf`**: every pair as a triangle, one legend in its empty top right, the summary's. A page's legend outside the axes on the right (`scatter`'s `legend = "right"`). The markers' fronts are over every category; the line joins the points no other beats on the two costs drawn, a staircase (`scatter`'s `joined = "step"`, `join_label`).
- **Duet matrix**: a facets composition with `strip = true`; each row of panels' fixed values (`<q> = v · …`) in a strip above it, the columns' over the top row alone, wrapped to a panel's width; `row_gap` between rows; cells at `[duet] aspect`; a cell's marks its `best_point`'s, named under the panels.
- **Sensitivity** (`[sensitivity]`): its grid's shares to 2 significant figures (`grid`'s `digits`), one below `least_share` (0.001) printed "·" (`least`); a term's quantities by their labels, a pair's wrapped at its ×; the terms in the analysis' order, the set's bars above on the same columns; past 40 observables (`views.SENSITIVITY_ROWS`) the grid goes over pages.
- **Distribution** (`[distribution]`): a panel a ranking metric, titled by its name (`stats.metrics.title_of`, else its symbol), in `rows` (2) rows (0: `columns`, 3, across), each `aspect` (1.6) wide to its height, the figure `figure_width` (12 in) wide (the developer's, 2026-12-09); a panel's title wrapped to its width. `look = "mpl"`: steps filled at a light alpha under their outline, a light grid, ticks out; `look = "root"`: ROOT's histogram, hollow, ticks inside on all four sides (minor too), no grid, a box of its entries, mean and RMS (bin middles weighted by their counts) upper right, the panel 40% taller above the bars for it. The good and bad thresholds in muted ink, good dashed and bad solid (`good_line`, `bad_line`), named once in the first panel's legend (`steps`' `threshold_styles`, `threshold_legend`; the facets' `legend_once`).
- **Strata** names a slice by its value's own label (`[quantities.<q>].points[].label`), the quantity's label before it unless the value's says `x = v`; a rule between quantities; a metric's column by its symbol (`stats.metrics.symbol`: `SYMBOLS`, else its id's tokens by `TOKENS`); category names above, each on the lowest level it overlaps none on, measured when drawn.
- **Parallel** by default (`[parallel]`): `paths = "field"`, `box = false` (no frame), `nodes = "table"` (a marker each value on its axis, the values a height holds in a table left of the axes, a column an axis; the figure widens by it). `nodes = "axes"` names each value beside its axis, as before. `split = true` (the developer's, for A4): two pages, `lines` (the lines over unnamed markers, the colour bar) then `nodes` (each value a marker named beside its axis, no line; the lines first, the developer's, 2026-12-09), the same geometry, so one reads the other; `false`: one figure as `nodes` says. `nodes_sorted = true` (the developer's, 2026-12-08): a quantity's values up its axis in the marginals' order (their matched effect, else their level), the best lowest, so the loss falls from the top on every axis as on the loss axis beside them; `false`, as their names sort (dr02 below dr16). The axes' height reaches every line's path, a field's bows too (`axes`' reach), so no curve is cut at the top or bottom. `loss_inversed = true` draws the loss axis downward, the best on top, and the sorted values with it (`axes`' `inverted`).

## Decisions

- **D1 The layout is look** (round 52, design 26): sizes and spacing are keys of stats' look, not constants in the forms.
