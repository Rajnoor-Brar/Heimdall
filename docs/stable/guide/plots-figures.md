---
id: plots-figures
summary: figure classes and what each builds, a stat set's view copied among a plot set's pages, types, and how a figure inherits [plot]
code: framework/plots/plot.py, framework/painter/figures/derive.py, framework/painter/figures/layout.py
---

# Figures

**On this page:** [defined](#defined) · [overlay](#overlay) · [merged is gone](#merged-is-gone) · [compare](#compare) · [derived](#derived) · [scan](#scan) · [sheet](#sheet) · [view](#view) · [Types](#types)

```toml
[plot.figures.tails]          # the figure's key
class        = "defined"      # how its pages are built (the default)
type         = "Hist1D"       # what is drawn; left out, from the objects
objects      = ["d04-*"]      # globs: the short name, the option-free path, or a variant's path
axes.y.scale = "log"          # any key of [plot]'s tree but its Run's own: for these pages only
```

A figure takes every page key of `[plot]`, each meaning what it means there; left out or `"default"` it is `[plot]`'s, and `"native"` the drawing tool's own. What concerns the whole Run stays in `[plot]`: `output.formats`, `data`'s file, map and legend, `style_file`. Every key: [settings](../../reference/settings/plot.md).

| Class | Built from | Pages |
|---|---|---|
| `defined` | an analysis object | `<batch>/<object>` |
| `overlay` | several objects of each point | `<batch>/<name>` |
| `compare` | the same objects across configurations | `results/<A>/<E>/compare/<name>/<batch>/<object>` |
| `derived` | a new object per point | `<batch>/<name>` |
| `scan` | one number per point against a swept quantity | `<batch>/<name>` |
| `sheet` | drawn pages, tiled | `plots/<set>/sheets/<name>` |
| `view` | a stat set's view, copied | `plots/<set>/<name>/` |

## `defined`

Takes over the pages of the objects it matches, also those `[plot].objects` leaves out. Two that match one object are refused: one recipe per page. It takes no `labels` or `name`.

## `overlay`

```toml
[plot.figures.eta_algorithms]
class   = "overlay"
objects = ["d02-x01-y01", "d11-x01-y01", "d12-x01-y01"]
labels  = ["$k_{T}$", "anti-$k_{T}$", "SISCone"]
```

A curve per object and point, labelled by `labels` plus the point's when the page has several. The ratio divides by the first curve. Titles are the first object's. Objects must be 1D.

## `merged` is gone

A set merges at drawing, by the same `rivet-merge -e` (statistics add, σ averaged): `[plot.sets.<s>] merge = { <quantity> = "all", how = "combine" }` ([sets](plots-sets.md)), and `combine` merges in the record for the whole configuration. `class = "merged"` is refused, naming that entry; `over` is no figure key.

## `compare`

```toml
[plot.figures.chains]
class          = "compare"
objects        = ["d01-*"]
configurations = ["default", "Demo/inproc_validation:default"]   # "<A>/<E>:<cfg>": another errand file's
labels         = ["chain", "in one process"]
```

Each curve is a configuration and a point. It needs two or more configurations, at least one of this file, with the same page and curve axes (checked at plan time). Drawn by each named configuration's plot stage once all have complete points; until then the stage says what it waits for.

## `derived`

```toml
[plot.figures.r15]
class   = "derived"
op      = "ratio"                # ratio, difference, sum (two objects); projection-x, -y (one 2D)
objects = ["d01-x01-y01", "d05-x01-y01"]
axes.y.label = "d01 / d05"
```

A new object `/FIGURES/<name>` in every point, in a copy of its YODA, made by `framework/painter/figures/derive.py` with YODA's Python. Two objects need the same binning. It is then an object like any: an overlay, merged or compare figure may name it.

## `scan`

```toml
[plot.figures.sigma_vs_pt0]
class = "scan"
x     = "pt0ref"                 # a curve axis whose values are numbers
y     = "sigma"                  # sigma, entries, integral, mean, bin:N
```

A curve per value of the other curve axes, drawn as markers. `integral`, `mean`, `bin:N` read one object. `x` cannot be a page axis nor banded, and a quantity of names cannot be an `x` yet.

## `sheet`

```toml
[plot.figures.paper_fig3]
class   = "sheet"
pages   = ["18x275/d02-x01-y01", "18x275/eta_algorithms", "*/r15"]   # globs of page names, in order
columns = 3
```

After a configuration's pages are drawn, tiled by pdflatex as vectors into `.pdf`, rendered to `.png` by pdftoppm. It takes no page keys, has no shared y title or legend, and does not take compare pages. A glob naming no page fails it.

## `view`

```toml
[plot.figures.board]
class = "view"
view  = "leaderboard"           # a view of the stat set its plot set reads
stats = "nnpdf"                  # or another stat set
```

Copies the folder `statistics/<stat set>/views/<view>/`, as the stats stage drew it, byte for byte into `plots/<set>/<name>/` after the pages: plot never draws a view. A view the set did not draw is said, and fails the figure. It takes no other key: its look is the stat set's. A metric figure (`class = "metric"`) is refused, naming the `metric` view that took its place ([plots-statistics](plots-statistics.md#views)).

## Types

| `type` | Drawn as | Default for |
|---|---|---|
| `Hist1D` | steps, error bars at bin centres (or a band, or none: `curves.errors`) | a 1D object |
| `Scatter2D` | a marker per bin with its error bar | a scan |
| `HeatMap` | one 2D object coloured by value, its scale on the right (`z_label`, `axes.z.scale`, `heat.map`) | a 2D object |

A heat map is per point of the batch, `<batch>/<object>/<point>`, coloured by `heat.map` (any colour map), an empty bin blank, its z range the bins' least to greatest. Its x and y are linear or log: `symlog` and `logit` are refused. No ratio, data or voiding; its ranges are its own figure's alone. A 1D object as a HeatMap, a 2D as a Hist1D or Scatter2D, and a 2D in an overlay are refused; to see a 2D object in 1D, project it with a `derived` figure.
