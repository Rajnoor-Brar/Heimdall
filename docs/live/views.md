---
id: live-views
summary: stats' views: the catalogue as data and a set's views; forms draw tables and compute nothing, compositions place them; the marks, one scale a figure, the CSV as drawn
affects: plots-statistics, plots-summary, ranking, plots-style
issue: none
code: framework/schema/views.toml, framework/stats/views.py, framework/plot/figures/views.py, framework/plot/figures/forms/__init__.py, framework/plot/figures/forms/marks.py, framework/plot/figures/forms/compose.py, framework/plot/figures/forms/grid.py, framework/plot/figures/forms/contour.py, framework/stats/style.toml, framework/schema/look.toml
---

# Stats' views, forms and compositions (live)

## Now holds

- **The catalogue** (round 44 P4): every view is an entry of `framework/schema/views.toml`, read by `stats/views.py`'s `catalogue()`; the reference page [views](../reference/views.md) is generated from it. An entry holds its question (`title`), the analyses whose tables it reads (`reads`), its `composition` and forms with their encodings, its colour scale's `kind`, `on`, `where` (S the summary, H the web page alone, R the report, E the explorer, P reachable from plot sets), `split` (a file a: none, pair, quantity, observable, matrix) and a `doc` line.
  - **`on`:** `true` (a default), `false` (drawn when a set names it), or a condition: `"varied >= 3"`, `"flagged"` (the ensemble flagged a point), `"declared"` (`metric` alone).
  - **A set's `views`** (`[stats.sets.<name>] views`): a plain list replaces the defaults; `"+id"` and `"-id"` add to them and take from them (the two forms are not mixed); `"+metric:<metric>:<quantity>"` declares a `metric` view, a metric of the registry. An unknown id is refused as the set is read, naming the key, with the nearest id.
  - **Left out, never an error:** a view whose analyses were not computed says which and why (`duets was not computed: fewer than two quantities are varied`); one whose condition fails says so (`1 quantities varied: it needs 3`). `views.chosen(given, computed, facts) -> [(View, why)]`, "" for a view drawn.
  - **A preparer a view** (`plot/figures/views.py`, `PREPARE[<id>]`) selects, joins and reshapes the set's tables into the rows its forms name, computing nothing: a cell is a table's number, a mark a table's rank or flag (`point_marks`: best, top `best_n`, vetoed, flagged). It yields an item a file, with keys laid into its encodings (an order, labels) and where it goes when that is its own: `strata`' summary holds the observables where the leader is worst (`slices/worst`, 10), the web page all.
  - **Where they go** (round 44 P5.3, V561): the summary is laid out by its questions (`summary_model.QUESTIONS`): Who is best (`leaderboard`, `ranks`), Marginals (`marginals`, `parallel`, `profile`, the duets, `sensitivity`, best by value), Where it goes wrong (`strata`, `consensus`, the pages' tables), Trade-offs (`pareto`, `correlations`). The PDF holds the views whose `where` has S, its PDF else its PNG, at most 0.42 of the page's height; a `duet_matrix` past 12 panels is the web page's alone (`views.PDF_PANELS`). The web page holds all, each linked to its CSV, its own (H alone) loaded lazily.
  - **The files:** `views/<view>/<item>[-page-<n>].<fmt>`, a declared view's colons as dashes (`views/metric-chi2_ndf-pdf/`); beside each image the CSV of what it drew, its colour ranges and notes in its header.
  - **The tables the views gained** (P4.1–P4.3): `values/quantities` (a point's value of each varied quantity), `values/bins` (20 equal bins over each ranking metric's point values, in log past a factor 100, with its thresholds: `distribution`'s, the analysis's own), `ensemble/<o>.curves` (each point's curve as a ratio to the band's median: `consensus`), `duets/<q>-<r>.observables` (the duet matrix over each of the leader's worst observables: `duet_slices`). A duet's cell is its stratum's mean, best or worst loss by `[duet] cell` (stats look).
- **A form** (round 44 P3, `plot/figures/forms/<form>.py`): `forms.draw(name, ax, rows, encoding, look, scale=None) -> Drawn`. `rows` are a table's (dicts, as its CSV reads); the **encoding** names which column is x, y, colour, text or group, and holds the form's options. A form orders, counts and averages nothing: an order, a clustering or a histogram's bins come in the table (V558).
  - **`Drawn`:** its artists, `marks` ({mark: the rows it went to}), the CSV it drew (`columns`, `rows`: the grid or rows as drawn), its colour `scale` (a `plot.scale.Range`) and `mappable` when it shades, and `notes` (a cut, a triangulation, a widened scale).
  - **Every encoding** may hold `labels` ({column: its label}: quantities by their labels on axes, ticks and titles; slugs in the CSV and file names) and `marks` (the column of a row's marks, default `marks`).
  - **Matplotlib** through `Figure` and `FigureCanvasAgg`, never pyplot, no mplhep; `forms.save` writes undated PDF and SVG, `svg.hashsalt` fixed: two calls give the same bytes.
- **The forms:**

  | Form | Draws | Encoding | Options |
  |---|---|---|---|
  | `grid` | a cell per (row, column), coloured, its value printed up to 12 × 12 where a cell has room (`grid.ROOM`, 18 × 8 pt); hatched where missing | `row`, `column`, `colour`, `text`, `kind` | `row_order`, `column_order` (an order given), `row_values`, `column_values` (cells beyond its rows'), `column_groups`, `log`, `mark_cells` |
  | `contour` | a field between samples, the samples on it | `x`, `y` (numbers, else refused naming them), `value`, `kind` | `fill`, `lines` (at 1.5× and 2× the best), `levels` (12) |
  | `table` | text in each column's format, the marks before a row | `columns`, `formats`, `shade` ({column: kind}) | `cut` (25, every vetoed kept) |
  | `bars` | a bar per row from a baseline | `row`, `length`, `segment` (stacked) or `group` | `signed`, `top`, `cap` (cut there, ▸), `orientation`, `base` |
  | `intervals` | a dot and its range, a thinner second range, rows under sections | `row`, `centre`, `low`, `high`, `low2`, `high2`, `section` | `reference`, `log` |
  | `dots` | every value of a row as a dot | `row`, `value`, `class` | `spread` (swarm, jitter), `summary` (median, box, none) |
  | `tiles` | headline numbers, label above, note below | `label`, `value`, `note` | `format`, `across` (4) |
  | `lines` | series over an ordered axis, a dash and a marker each | `x`, `y`, `series`, `band` | `log_x`, `log_y`, `along` (`y`: the ordered axis up the side) |
  | `steps` | a level across each bin; bins that touch one line | `low`, `high`, `value`, `error`, `series`, `band` | `thresholds` (values, or a column of them), `log_x` (or a column saying so), `log_y` (or `"symlog"`, linear within ±`linthresh`, said) |
  | `scatter` | a mark per row, a subset joined | `x`, `y`, `class`, `x_error`, `y_error`, `join`, `join_order` | `joined` (straight, step), `reference` (diagonal or a level) |
  | `axes` | a polyline per row across axes, each its own scale; words labelled throughout, the best on top | `axes`, `colour`, `row`, `kind` | `paths`, `fan`, `orders` ([paths](parallel-paths.md)) |
  | `tree` | a dendrogram from (parent, child, height) | `parent`, `child`, `height`, `names` | `order` (the clustering's) |

  - **`grid`** (V559): a numeric axis' cells span the midpoints between neighbouring values, its outer cells a half gap out, ticked at the sampled values; a quantity spanning more than a factor 100 (all above 0) sits on a log axis, its midpoints in log; words take equal slots.
  - **`contour`**, the one form that computes: samples on a mesh (each x with each y, at least half the nodes sampled) are drawn on that mesh, a missing sample's cells masked; scattered samples are triangulated (Delaunay), and the form says so. The field never passes the outer samples.
- **The marks** (`marks.py`), one helper for every form: best ★, the top `best_n` ringed ○, vetoed ×, flagged ◆; on axes at the row's point, in text before its label. A row's marks are a word, words apart by spaces or commas, or a list.
- **A colour scale** (`forms.colour_scale`): `scale.range_of` over the values by the encoding's `kind`, floored by the look's least spread for it ([scales](scales.md)); log where `log` asks, or by default a loss or a cost above 0 spanning more than a factor 100. Its colour map is the look's **`[scale.kind.<kind>] map`** (`stats/style.toml`): loss and cost `viridis_r` (low bright), share `report_scale`, correlation `vik` (diverging about 0), value `viridis`; series, segments and groups take the value map's colours evenly placed. A shaded form's CSV header gives its range (`forms.range_line`).
- **A composition** (`compose.compose(spec, tables, look) -> [Out]`): a spec names its composition and forms, each `{form, encoding, table}` (`table` one of `tables`, default ""). An `Out` is a figure, its name in its view's folder ("" for one figure), its panels' `Drawn`s and their notes. On `subplot_mosaic`, the constrained layout.

  | Composition | Places |
  |---|---|
  | `layer` | `forms` in order on one axes |
  | `sides` | `main`, and `top`, `bottom` (sharing its x), `left`, `right` (its y) |
  | `facets` | `form` a panel per stratum of `by`: one quantity a near-square grid, two rows × columns, more duets' split (Q3: refused where it would average one); 36 panels a page, `page-<n>` past it; a grid's panels hold the whole table's cells, labelled by the outer panels alone (`compose.aligned`) |
  | `repeat` | `form` over `encodings`, or over `pairs` as a triangle, a panel a pair |
  | `concat` | `panels` side by side, `columns` a row, nothing shared |
  | `split` | `form` a figure per value of `by`, named by it |

  - **One scale a figure:** every shaded panel of a `layer`, `facets` or `repeat` takes `range_of` over the union of its panels' values (a `facets` scale is the whole table's, across its pages), and the figure one colour bar. `concat` gives each panel its own.
  - **A figure's height** follows its labelled rows (`bars`, `intervals`, `dots`, `grid`, `table`: 0.17 in a row); a side's axis shared with the main is labelled by the main alone.
  - **`link`** is the explorer's (round 43): refused, naming it.
- **Not drawn:** pie and donut (angles read worse than lengths: `bars`), radar (area grows with axis order: `axes`), 3D surfaces (occlusion: `grid`, `contour`), violin (a density not computed: `dots` with a box), insets (a scale inside a scale: `sides`), dual y-axes (false crossings: `concat`), Sankey, network (no flows asked).

## Decisions

- **V558** (K8) A form draws a table and computes nothing; a view is a composition of forms. `contour` is the only form that computes (its field), and a histogram's bins are its analysis's, drawn by `steps`. Gave up: a drawer per page with its statistics inside.
- **V559** (K7) Two quantities are a heat grid by default, a cell per sampled pair and a hatched cell where none is; `contour` is asked for, never a triangulation by default. Supersedes V504's triangulation, which the landscape keeps until `duet` takes it. Gave up: filled contours over a sweep, which colour space nobody computed.
- **V560** Views are data: `views.toml` holds every view, a set's `views` replaces or edits the defaults, and a default that cannot run is left out with why, never an error. Gave up: a drawer a page choosing its own figures, and a `[views]` table of on and off switches.
- **V561** The summary is laid out by its questions, each answered by views and their tables; the PDF holds what fits, the web page all. The landscape is the `duet` view. Gave up: a section a drawer, and a landscape figure beside the duet's.

## Stable pages need

- `plots-statistics`: the catalogue, a set's `views` and what is left out with why; the forms and compositions a view is made of, the marks, one scale a figure, the CSV beside each image.
- `plots-summary`: its four questions, what the PDF holds and the web page.
- `ranking`: the leaderboard and ranks views.
- `plots-style`: `[scale.kind.<kind>] map`.
