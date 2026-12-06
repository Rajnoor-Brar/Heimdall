---
id: live-views
summary: stats' forms and compositions: a form draws a table on one axes and computes nothing, a composition places forms on a figure; the marks, one scale a figure, the CSV as drawn
affects: plots-statistics, plots-style
issue: none
code: framework/plot/figures/forms/__init__.py, framework/plot/figures/forms/marks.py, framework/plot/figures/forms/compose.py, framework/plot/figures/forms/grid.py, framework/plot/figures/forms/contour.py, framework/stats/style.toml, framework/schema/look.toml
---

# Stats' forms and compositions (live)

## Now holds

- **A form** (round 44 P3, `plot/figures/forms/<form>.py`): `forms.draw(name, ax, rows, encoding, look, scale=None) -> Drawn`. `rows` are a table's (dicts, as its CSV reads); the **encoding** names which column is x, y, colour, text or group, and holds the form's options. A form orders, counts and averages nothing: an order, a clustering or a histogram's bins come in the table (V558).
  - **`Drawn`:** its artists, `marks` ({mark: the rows it went to}), the CSV it drew (`columns`, `rows`: the grid or rows as drawn), its colour `scale` (a `plot.scale.Range`) and `mappable` when it shades, and `notes` (a cut, a triangulation, a widened scale).
  - **Every encoding** may hold `labels` ({column: its label}: quantities by their labels on axes, ticks and titles; slugs in the CSV and file names) and `marks` (the column of a row's marks, default `marks`).
  - **Matplotlib** through `Figure` and `FigureCanvasAgg`, never pyplot, no mplhep; `forms.save` writes undated PDF and SVG, `svg.hashsalt` fixed: two calls give the same bytes.
- **The forms:**

  | Form | Draws | Encoding | Options |
  |---|---|---|---|
  | `grid` | a cell per (row, column), coloured, its value printed up to 12 × 12; hatched where missing | `row`, `column`, `colour`, `text`, `kind` | `row_order`, `column_order` (an order given), `column_groups`, `log` |
  | `contour` | a field between samples, the samples on it | `x`, `y` (numbers, else refused naming them), `value`, `kind` | `fill`, `lines` (at 1.5× and 2× the best), `levels` (12) |
  | `table` | text in each column's format, the marks before a row | `columns`, `formats`, `shade` ({column: kind}) | `cut` (25, every vetoed kept) |
  | `bars` | a bar per row from a baseline | `row`, `length`, `segment` (stacked) or `group` | `signed`, `top`, `cap` (cut there, ▸), `orientation`, `base` |
  | `intervals` | a dot and its range, a thinner second range, rows under sections | `row`, `centre`, `low`, `high`, `low2`, `high2`, `section` | `reference`, `log` |
  | `dots` | every value of a row as a dot | `row`, `value`, `class` | `spread` (swarm, jitter), `summary` (median, box, none) |
  | `tiles` | headline numbers, label above, note below | `label`, `value`, `note` | `format`, `across` (4) |
  | `lines` | series over an ordered axis, a dash and a marker each | `x`, `y`, `series`, `band` | `log_x`, `log_y` |
  | `steps` | a level across each bin; bins that touch one line | `low`, `high`, `value`, `error`, `series`, `band` | `thresholds`, `log_y` |
  | `scatter` | a mark per row, a subset joined | `x`, `y`, `class`, `x_error`, `y_error`, `join`, `join_order` | `joined` (straight, step), `reference` (diagonal or a level) |
  | `axes` | a polyline per row across axes, each its own scale | `axes`, `colour`, `row`, `kind` | — |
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
  | `facets` | `form` a panel per stratum of `by`: one quantity a near-square grid, two rows × columns, more duets' split (Q3: refused where it would average one); 36 panels a page, `page-<n>` past it |
  | `repeat` | `form` over `encodings`, or over `pairs` as a triangle, a panel a pair |
  | `concat` | `panels` side by side, `columns` a row, nothing shared |
  | `split` | `form` a figure per value of `by`, named by it |

  - **One scale a figure:** every shaded panel of a `layer`, `facets` or `repeat` takes `range_of` over the union of its panels' values (a `facets` scale is the whole table's, across its pages), and the figure one colour bar. `concat` gives each panel its own.
  - **`link`** is the explorer's (round 43): refused, naming it.
- **Not drawn,** each for its reason: pie and donut (angles read worse than lengths: `bars`), radar (area grows with axis order: `axes`), 3D surfaces (occlusion and perspective hide values: `grid`, `contour`), violin (a density the table did not compute: `dots` with a box), insets (a second scale inside the first: `sides`), dual y-axes (two scales on one axis invite false crossings: `concat`), Sankey and network (no question the analyses answer needs flows or graphs).

## Decisions

- **V558** (K8) A form draws a table and computes nothing; a view is a composition of forms. `contour` is the only form that computes (its field), and a histogram's bins are its analysis's, drawn by `steps`. Gave up: a drawer per page with its statistics inside.
- **V559** (K7) Two quantities are a heat grid by default, a cell per sampled pair and a hatched cell where none is; `contour` is asked for, never a triangulation by default. Supersedes V504's triangulation, which the landscape keeps until `duet` takes it. Gave up: filled contours over a sweep, which colour space nobody computed.

## Stable pages need

- `plots-statistics`: the forms and compositions a view is made of, the marks, one scale a figure, the CSV beside each image.
- `plots-style`: `[scale.kind.<kind>] map`.
