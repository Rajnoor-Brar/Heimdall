---
id: settings-plot
summary: every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect
code: framework/schema/run.toml
generated: true
---

Generated from the code; change it there. `heimdall utils explain <key>` says the same. The look keys of the same tables (base.toml's) have their own page.

# `[plot]`

[`objects`](#objects) · [`sets`](#sets) · [`looks`](#looks) · [`derived`](#derived) · [`across`](#across) · [`across_from`](#across_from) · [`only_import_used`](#only_import_used) · [`draw`](#draw) · [`split`](#split) · [`workers`](#workers) · [`max_tasks_per_child`](#max_tasks_per_child) · [`stop_grace`](#stop_grace) · [`style_file`](#style_file) · [`titles`](#titles) · [`data`](#data) · [`output`](#output) · [`text`](#text) · [`axes`](#axes) · [`curves`](#curves) · [`ratio`](#ratio) · [`label`](#label) · [`fits`](#fits) · [`pads`](#pads) · [`legend`](#legend) · [`heat`](#heat) · [`figures`](#figures)

## `objects`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

- `"default"`: the layer below's value, as if left out

Matched against the option-free YODA path (`/photo_eic/d01-x01-y01`) or any variant's path. No object matching is an error.

## `sets`

| Type | Default | Acceptable |
|---|---|---|
| list of integers or strings or lists or tables or table | — | — |

The pages' batches, instead of the `plot_points` grid. An entry is a selector, a list of them (`set<k>`, its place), or a table. A selector is a 1-based index (as `point i/n` counts), a point's name, a glob of names (`"sh3_NNPDF40*"`), a tag of a quantity's (`"py8"`: every point with it), `"quantity=tag"`, or `"all"`; a string entry names its folder (`"pdf=X"` → `pdf-X`); its points are its curves, in the order named. A table (`[[plot.sets]]`): `name` (its folder, default `set<k>`), `points` (selectors), `where` (a filter: only the points it matches, its quantities neither paged nor in a batch's name), `pages` (a filter whose quantities are the page axes: a batch per combination of their values among the set's points, `<set>/<batch>/<object>`; or a list of them, each making its batches in turn, a batch made once), `curves` (a filter, or a list of them: the union, in order), `merge` (an entry or a list: `{ pdf = ["a", "b"], how = "linear", label = "…", tag = "…", band = false | "minmax" | "std", settings = { … } }`, a quantity whose values become one curve, by `how`: `combine` pools the points' statistics (rivet-merge), any mean of `heimdall utils explain ranking`'s catalogue merges bin by bin, `linear` the default; a quantity is in one of pages, curves and merge), `reference` (a filter: the curve moved first on each page), `stats` (the stat set its pages' numbers are read from: a declared one; else its namesake, else `all`), `look` (`{ colour = "<q>", line = "<q>" }`, or `"palette"`; with none, two varying curve axes: the one of at most 4 values the line), and any page key of `[plot]` (its tables' too: `axes`, `curves`, …) and `objects` for its pages. A filter is `{ quantity = "all" | tag | glob | "!tag" | number | [those] }`: every combination of its quantities' values (an outer product). In `curves`, a value may carry its curves' look: `{ tag = "…", colour, line, width }`, or several values' in order, `{ tags = "all" | […] (or all = true), colours = […], lines = […], widths = […] }` (`color`, `colors` accepted). A swept quantity a table names in neither pages nor curves, taking several values, pages too, and the stage says so. A selector, tag or quantity no point has is refused at plan time. merged, scan and compare figures page by `plot_points` only. A figure may override it.

## `looks`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

[plot.looks.<quantity>]: a value's look on every page and in every Run, by its tag: a colour (as `[quantity].styles` takes it) or a look, as `[quantity].styles` holds one. A tag a Run does not have is unused, so a value commented out keeps its look. Over the quantity's own styles; a set's look, and a curves filter's styled values, over it; a set's automatic look leaves an axis with looks alone.

## `derived`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

[plot.derived.<name>]: a plot-time quantity, in no identity, named as a quantity is in a set's `pages`, `curves`, `where`, `look` and `reference`. `from`: the quantity whose values are lists; `part`: which element of each (from 0); its values are the distinct parts, in the order they first appear. `tag` and `label` are Python formats of the part (`{}`, `{:02d}`): left out, the tag is the part as text and the label `<axis label> = <part>`. `axis_label`: the axis's own label, what a reader sees for it; left out, its source's label with the part, `$E$ (part 1)`. Refused at plan time, naming the source's value: a name already a quantity's, a source that is no quantity, a value not a list or too short, a format that fails on a part, two parts with one tag; and in `[ranking].by`

## `across`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Sets of the Runs of this errand together, as `[plot.sets.<name>]` are of one Run's points, with more axes: `@events` (each Run's event count, tags like `10M`), `@run` (its folder), `@configuration` and, when a Run is marked, `@mark` (each Run's mark; an unmarked Run's labelled `unmarked`). `@events` and `@mark` each page a set that does not name it. Kept in `results/<A>/<E>/plot.toml`, drawn by `heimdall plot <A>/<E>/across` into `results/<A>/<E>/plots/<set>/` and `statistics/[<set>/]`; which Runs, and how, is `[plot.across_from]`

## `across_from`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The Runs together's `[from]`: written into `results/<A>/<E>/plot.toml` over its defaults (every Run, `prefer = "last"`) when a job writes that document, and by `heimdall plot <A>/<E>/across --with <config> --keep style`; without this table a sync leaves the document's `[from]` as it is. Its keys are `[plot.across_from]`'s.

## `only_import_used`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

At each write of a Run's `plot.toml`: `[plot.looks.<q>]` keeps the tags its points use, a set whose filters select none of its points (or that names a quantity the Run has not) is left out, `totality` never, and a `curves` value's look of an unused tag goes. A kept document gains the looks of values new to it, said; a look already written is never changed. `[quantities]` keeps every value.

## `draw`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The names of the sets `heimdall plot` draws when it is given none (`--sets`), every set by default; a job writes `[errand].draw` here. A name no set has is refused.

## `split`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 1 |

At most this many points on a page: each batch (a `plot_points` batch, or a set) cut into pages in point order, `<batch>-<k>` (`part<k>` with no batch): 24 points, `split = 3`, 8 pages. A curve is labelled by the quantities that differ on its page. A figure may override it.

## `workers`

| Type | Default | Acceptable |
|---|---|---|
| integer | `4` | at least 1 |

A command draws `min(jobs, cores of this process's affinity, workers)` at once, through one pool it keeps for every pass (round 41): under `taskset -c 0-5`, at most six whatever the machine has; 1 draws in-process.

## `max_tasks_per_child`

| Type | Default | Acceptable |
|---|---|---|
| integer | `100` | at least 1 |

Jobs a drawing worker runs before it is replaced: a leak in one drawing stays small.

## `stop_grace`

| Type | Default | Acceptable |
|---|---|---|
| number | `10` | at least 0 |

Seconds a stop (Ctrl-C, heimdall runs -s, a pause) lets running drawings finish before they are ended.

## `style_file`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

- `"default"`: the layer below's value, as if left out

A style file over base.toml, in base.toml's tables (`[curves] errors = "band"`), under `[plot]`'s own look keys.

## `titles`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Seven slots of page text around the frame, each a string: `top_center` above it, `top_left` and `top_right` just above its corners; `right_up`, `right_middle`, `right_bottom` beside its right edge, turned to read downward, and `right_ratio` beside the ratio pad. The analysis's own Title and LegendTitle take the places `file_native` names in order (top_left, right_up unless set) where no layer sets the slot. A set's and a figure's `titles` lay over [plot]'s key by key. A right slot is refused on a heat map, whose colour scale is there. A figure may override it.

## `data`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Reference data and which object each maps to, whether it is drawn, and its look (base.toml's `[data]`): `[plot.data]`'s keys. A figure may override it.

## `output`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The files a page is: `formats`, and base.toml's `[output]` (size, aspect, background, dpi, font, `margins`) A figure may override it.

## `text`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The text sizes, in points: base.toml's `[text]` A figure may override it.

## `axes`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The axes together: `auto_range`, `range_pad` and base.toml's `[axes]`; each axis its own table, `[plot.axes.x]` and `[plot.axes.y]` (`range`, `gutter`, `label`, x's `categories`, and the look's `scale` and `ticks`), `[plot.axes.z]` a heat map's colours (`scale`) A figure may override it.

## `curves`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

What the curves are (`band`, `between`, `normalise`, `void_empty`, `min_entries`) and how they look (base.toml's `[curves]`: palette, width, lines, errors, fill, alphas) A figure may override it.

## `ratio`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The ratio pad: `show`, and base.toml's `[ratio]` A figure may override it.

## `label`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

An analysis label block (round 32 C3), drawn inside the frame at `place` when `show` is true. Off by default. Refused where legend.position names the same corner. A figure may override it.

## `fits`

| Type | Default | Acceptable |
|---|---|---|
| list of tables | — | — |

Fits of the page's curves (round 31): each `{ curve = "<label>" (the first when left out), model = "pol0"…"pol5" | "exp" | "gauss" | "power" | an expression in x (names, numbers, + - * / **, exp, log, sqrt, sin, cos), range = [low, high] (the curve's bins when left out), draw = "line" | "band", show = "legend" | "box" | "none", label ("<model> fit"), start = { parameter = value } }`. A polynomial is fitted by weighted least squares (numpy); the rest by iminuit (`bifrost -python iminuit`), else not drawn, with a warning. Its line is dashed in its curve's colour over the range, a band ±1σ from the covariance; its parameters and χ²/ndf in the legend entry or a box. A pad's `reference = "fit:<label>"` compares with it. statistics/[<set>/]numbers/fits.csv holds each fit's numbers. A figure's list replaces [plot]'s. A figure may override it.

## `pads`

| Type | Default | Acceptable |
|---|---|---|
| list of tables | — | — |

Pads under the main frame, in order, sharing its x axis (round 30): each `{ reference = "data" | "<a curve's label>", curves = [labels] (all but the reference when left out), kind = "ratio" | "difference" | "pull" (ratio when left out), range = [low, high], height, label }`. A ratio pad divides each curve by its reference (on the reference's bins, as the ratio pad does); a difference pad subtracts it; a pull pad shows (curve − reference) / √(σc² + σr²), its window symmetric about 0. `height` is the pad's part beside the main frame's `ratio.heights[0]` (`ratio.heights[1]` when left out); `range` the y range shown (found from the pad's values when left out); `label` its y title ("MC / Data", "/ <label>", "− …", "pull vs …" when left out). A pad against data on a page with none is left out, with a warning. With pads, `ratio.show` draws no other pad; without, `ratio.show` is the one ratio pad it was. A figure may set its own list, which replaces [plot]'s. A figure may override it.

## `legend`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The legend: its first line (`header`), a metric after each entry (`metric`), and base.toml's `[legend]` A figure may override it.

## `heat`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

A heat map's colour map: base.toml's `[heat]` A figure may override it.

## `figures`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

`[plot.figures.<figure>]`: a recipe for pages, with every page key of `[plot]` for its own.

## `[plot.output]`

[`formats`](#formats) · [`numbers`](#numbers) · [`working`](#working)

### `formats`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | `["pdf"]` | `"pdf"`, `"png"`, `"svg"`, `"eps"` |

- `"default"`: the layer below's value, as if left out

`pdf`, `png`, `svg`, `eps`. A drawing writes `plots/<set>/index.html`: a section per batch, each page by its PNG or SVG, else an embedded PDF, linked to every format; add `png` for thumbnails a browser shows at once.

### `numbers`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

- `"default"`: the layer below's value, as if left out

Round 35 (H6): the curve's label, `lo`, `hi`, the value and its errors below and above, after every engine step, and with a ratio pad the curve over the reference on that bin with its errors; a header of `#` lines from the page's method record (normalise, voids, the statistics' span, the data's alignment, the x rule). Written from the numbers the page drew, never computed again.

### `working`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

- `"default"`: the layer below's value, as if left out

Round 35: the voided bins hatched, the x gutters shaded, the statistics' span bracketed, and a box naming the data's alignment, the normalisation and each curve's factor, the voids and the span, all from the page's method record. Its own file: the page itself is unchanged, byte for byte.

## `[plot.axes]`

[`auto_range`](#auto_range) · [`range_pad`](#range_pad)

### `auto_range`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

Trim x to the bins with content, in curves and data. A figure may override it.

### `range_pad`

| Type | Default | Acceptable |
|---|---|---|
| integer | `0` | at least 0 |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

Whole bins kept either side of the filled ones. A figure may override it.

## `[plot.axes.x]`

[`range`](#range) · [`gutter`](#gutter) · [`categories`](#categories) · [`label`](#label-1)

### `range`

| Type | Default | Acceptable |
|---|---|---|
| list of numbers or strings | — | — |

The x axis limits, `[minimum, maximum]`, each end a number or `"default"`: the layer below's end (a figure's `["default", 10]` keeps `[plot]`'s minimum), and in `[plot]` the range the page calculates. They only show: the statistics are taken over the calculated range. A heat map takes them from its own figure alone; a heat map's are kept within its histogram and widened to whole bins, and a range that misses the histogram is refused. A figure may override it.

### `gutter`

| Type | Default | Acceptable |
|---|---|---|
| number | — | at least 0 |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

Widens x by g of its span, symmetrically (in decades on a log axis). `"default"`: the range the bins give. A figure may override it.

### `categories`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

Names each bin of a numeric object, in order, and draws it as a categorical axis: a tick per bin with its name, bin i at i ± ½. Refused when the count differs from the object's bins. An object with a string axis (a `BinnedHisto<s>`) is categorical by itself. On a categorical axis `range` and `gutter` are refused, x is linear, and data aligns with the MC by name. `"default"`: none. A figure may override it.

### `label`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

The axis titles (LaTeX) A figure may override it.

## `[plot.axes.y]`

[`range`](#range-1) · [`gutter`](#gutter-1) · [`label`](#label-2)

### `range`

| Type | Default | Acceptable |
|---|---|---|
| list of numbers or strings | — | — |

The y axis limits, `[minimum, maximum]`, each end as in `axes.x.range`. It only cuts what is drawn: the statistics and the ratios are the curves' own values, and the ratio pad cuts at its own range. A numeric end holds when a curve passes it: mpl clips the curve, and a point's bar or a band reaching in, at the frame, and mark each bin past it with a thin line in the curve's colour, 2 px outside the frame (inside where a joined ratio pad leaves no room); curves past it in one bin share its width. The data are never marked, nor a value <= 0 on a log axis. A figure may override it.

### `gutter`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.5` | at least 0 |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

The top of the y axis at (1 + g) × the largest drawn value (on a log axis, g of the decades shown); `0`: no headroom. `"native"`: no gutter, the tool's own range (a v2 file's [plot] says `"default"`) A figure may override it.

### `label`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

The axis titles (LaTeX) A figure may override it.

## `[plot.curves]`

[`band`](#band) · [`between`](#between) · [`normalise`](#normalise) · [`void_empty`](#void_empty) · [`min_entries`](#min_entries)

### `band`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

Curve axes drawn as an envelope: per value of the other curve axes, one curve, the band quantity's first value, with the min–max of all its values shaded around it in the curve's colour (the usual PDF or scale band). Its legend entry ends `(<q> envelope)`; its own statistical errors are not drawn. A name that is not a curve axis of the configuration (swept, not `plot_points`, not combined) is refused at plan time. mpl draws the same envelope as mkhtml's error band. A figure may override it.

### `between`

| Type | Default | Acceptable |
|---|---|---|
| list of tables | — | — |

Each entry shades between two curves of a page, bin by bin: `from` and `to` are curve filters, as a set's `reference` is (`{ quantity = tag }`), and on each page each must match exactly one curve, or the page is refused naming how many it matched; the two curves must have the same bins, or the page is refused naming the first edge that differs. `colour` is the shading's (`from`'s curve's when left out; a colour as `[quantity].styles` takes it), `alpha` its opacity, 0 to 1 (when left out, as a curve's fill's is found: `curves.fill_alpha` where set above base.toml, else the colour's `aa`, else base.toml's), `label` its legend entry, a box (none when left out); `fill_style` and its hatch's `hatch_colour`, `hatch_alpha` and `hatch_width` as a curve style's (`solid` when left out). Drawn after the curves' fills and before their bands and lines, in the main frame and, divided by the reference, in the ratio pad. A set or a figure may set its own list, which replaces [plot]'s. A figure may override it.

### `normalise`

| Type | Default | Acceptable |
|---|---|---|
| string or true or false | `false` | `"area"`, `"data"`, `"reference"`, `"first"`, `false` |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

`"area"`: every curve, and the data, scaled to unit area, Σ value × bin width over the bins drawn (after voiding and the data's alignment), so pages compare shapes. `"data"`: each curve scaled to the data's area over the data's bins (a page without data is refused); `"reference"`: to the page's reference's (the data, else the first curve); `"first"`: every curve and the data divided by its first drawn bin, which is then 1 (round 32 C6). The y label stays the `.plot`'s: set `axes.y.label` (e.g. `"$1/\sigma\,\mathrm{d}\sigma/\mathrm{d}E_T$"`) on the pages it applies to. A figure may set it for its own. A figure may override it.

### `void_empty`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

Blank a bin that is zero in **every** curve. A figure may override it.

### `min_entries`

| Type | Default | Acceptable |
|---|---|---|
| integer | `0` | at least 0 |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

Blank a bin that fewer raw entries went into, in **any** curve (read from the `/RAW` twin; objects without one are not voided this way) A figure may override it.

## `[plot.data]`

[`use`](#use) · [`file`](#file) · [`legend`](#legend-1) · [`map`](#map)

### `use`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

`false`: the `[plot.data]` table stays in the file but is not drawn, and a ratio pad (`ratio.show`) divides each curve by the page's first curve, the first value of its curve axis. A figure may override it.

### `file`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

`rivet:<Analysis>`: Rivet's own reference file (`build/Rivet/`, then `rivet-config --datadir`, `.yoda`, `.yoda.gz` or `.yoda.h5`); otherwise a path under `datasets/` (not in git): a YODA file, or a table (`.csv`, `.tsv`), a ROOT file or a HEPData submission (an archive, a `.yaml`, a folder), read through its conversion in `.cache/datasets/` (doc:live-formats)

### `legend`

| Type | Default | Acceptable |
|---|---|---|
| string | `"Data"` | — |

The data's legend entry.

### `map`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

MC object name (`d01-x01-y01`) → reference path. **Explicit only**, never matched by name. A value `"rivet:<Analysis>"` is that analysis's `/REF/<Analysis>/<object>` in Rivet's own reference file, found as Rivet finds it (RIVET_DATA_PATH first); the page document records the file, the analysis and Rivet's version. A value `"hepdata:<record>/<object>"` is `/REF/<record>/<object>` in `datasets/hepdata/<record>.zip` (or that folder; `heimdall utils hepdata <record>` fetches it); the page document records the record and the archive's sha256. A file without a map, or a map without a file (unless every value is `rivet:` or `hepdata:`), is an error.

## `[plot.ratio]`

### `show`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

A ratio pad: each curve over the data, or over the first curve when there are no data. A figure may override it.

## `[plot.legend]`

[`header`](#header) · [`metric`](#metric) · [`names`](#names)

### `header`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

- `"default"`: the layer below's value, as if left out
- `"native"`: what the drawing tool does by itself, at any level

The legend's first line, inherited the same way. Children inherit every key their parent has and a key means the same at both levels. A figure may override it.

### `metric`

| Type | Default | Acceptable |
|---|---|---|
| string | `"none"` | `"none"`, `"rank"`, `"loss"`, `"area"`, `"abs_area"`, `"yield_weighted_abs_dev"`, `"yield_ratio"`, `"mean_bin_ratio"`, `"mean_abs_ratio_dev"`, `"chi2"`, `"chi2_ndf"`, `"chi2_sigma"`, `"poisson_dev"`, `"tail_excess_sigma"`, `"log_yield_ratio"`, `"log_dev_shrunk"`, `"log_dev_l4"`, `"consensus_dev"`, `"js_divergence"`, `"ad_distance"`, `"w1_shift"`, `"tilt"`, `"pull_autocorr"`, `"peak_pull2"`, `"peak_deviance"`, `"log_ratio_roughness"`, `"runs_z"`, `"bump_z"`, `"n_eff"`, `"hole_fraction"`, `"log_roughness"`, `"smoothness_chi2"`, `"tail_nonlinearity"`, `"tail_slope"`, `"negative_share"`, `"band_depth"`, `"peak_bin_ratio"`, `"yield_sign"` |

One of a statistics table's metrics, or one of the registry (`heimdall utils explain plot.legend.metric` lists them), after each curve's legend entry, read from the stat set the page's set reads (its `stats`, else its namesake, else `all`) by the curve's point and the page's observable; nothing is measured for it. `loss`: the point's loss on that observable; `rank`: its place on that observable's board in the set (statistics/[<set>/]numbers/observables/<o>.csv). A point the set lacks shows –, said once a set; with no data, the first curve is the reference and gets none. A figure may override it.

### `names`

| Type | Default | Acceptable |
|---|---|---|
| string or list or table | `"auto"` | — |

Which of the quantities that differ among a page's curves its legend entries name (round 40). `"auto"`: every one that differs (when none does, every one). A list, `["E_e", "Q2_min"]`: only those, in that order, where they differ on the page. `{ hide = ["pdf"] }`: every one that differs but these. `[]`: no quantity, the entries blank, the curves told apart by their looks. A name matches a group of entangled quantities holding it; naming a derived axis shows it, hiding its source hides it. Text only: a curve keeps its colour and line. A name that is no quantity of the run is refused at check. An errand's page key, not a look: set in [plot.legend], a set's own legend or a figure's, never in a style file. A figure may override it.

## `[plot.figures.<name>]`

[`class`](#class) · [`type`](#type) · [`name`](#name) · [`objects`](#objects-1) · [`view`](#view) · [`stats`](#stats) · [`weight`](#weight) · [`op`](#op) · [`x`](#x) · [`y`](#y) · [`pages`](#pages) · [`columns`](#columns) · [`over`](#over) · [`configurations`](#configurations) · [`labels`](#labels)

### `class`

| Type | Default | Acceptable |
|---|---|---|
| string | `"defined"` | `"defined"`, `"overlay"`, `"merged"`, `"compare"`, `"derived"`, `"scan"`, `"sheet"`, `"view"` |

How the pages are built. `defined`: an analysis object's own pages, `<batch>/<object>`, its curves the batch's points (and option variants). `overlay`: several objects of each point on one page, `<batch>/<name>`; a curve per object and point, labelled by `labels` (plus the point's, when the page has several); a ratio divides by the first curve. `merged`: the objects' pages, `<batch>/<name>/<object>`, with the points merged over the `over` axes: per value of the other axes, their YODAs merged by the combine folder's command (`rivet-merge -e`: statistics add, σ averaged), once per change of a member's YODA, into `.cache/…/merged/<name>/`. The run keeps its points apart; the figure alone merges them (`combine` merges them for the whole configuration). `sheet`: drawn pages laid out in a grid (`pages`, `columns`; below). `view`: a stat set's view (`view`, `stats`; below), its files copied into the plot set's folder as the stats stage drew them, never drawn again. `metric` is gone (round 50): a metric over a quantity's values is the stats view `metric`. `compare`: the objects' pages across configurations, `<E>/compare/<name>/<batch>/<object>` beside the configurations' own folders (in `records/` and `results/`). A curve per configuration and point (or combined group), labelled by the configuration (`labels`, else its `folder`) and then the point's curve axes. The configurations must have the same page and curve axes (checked at plan time); the figure is drawn by the plot stage of each of them once all have complete points, and says what it waits for otherwise (`heimdall plot` draws it too). `derived`: a new object per point, `/FIGURES/<name>` (`/FIGURES:R=0.4/<name>` per analysis-option variant): `op = "ratio"`, `"difference"` or `"sum"` of its two objects (histograms made estimates first; the same binning, else an error naming both), or `"projection-x"`/`"projection-y"` of its one 2D object (summed over the other axis: a histogram's weights, an estimate's values × widths, as a Scatter2D whose x ranges are the bins). It is appended to a copy of each point's YODA (`.cache/…/derived/`, remade when the product or the figures change, by `framework/plot/figures/derive.py`: YODA's Python, so `gjallarhorn`), and is then an object like any: its pages `<batch>/<name>` (labels from its first object's `.plot`; set `axes.y.label`), an overlay or a merged or compare figure may name it (`"r15"`). `scan`: one number per point against a swept quantity: `x` a curve axis whose values are numbers, `y` = `sigma` (the point's `/_XSEC`), `entries` (its events, or its object's raw entries), or `integral`, `mean`, `bin:N` of its one object. A page per batch, `<batch>/<name>`, a curve per value of the other curve axes: a Scatter2D, a point per x value with an x range halfway to its neighbours centred on it (so it can be drawn as a bin; it is drawn as markers, `type = "Scatter2D"`). Axis titles: the quantity's name and the y read, until set. A quantity of names (PDF sets) cannot be an x yet.

### `type`

| Type | Default | Acceptable |
|---|---|---|
| string | — | `"Hist1D"`, `"Scatter2D"`, `"HeatMap"` |

What is drawn: `Hist1D`, steps per curve; `Scatter2D`, a marker per bin at its centre with its y error, in the curve's colour (`data.marker`, `data.marker_size`), as the data are drawn; the legend shows the marker. The page TOML says `markers = true`; mkhtml and mpl draw the curves as they draw points (`ConnectBins=0`, with their x bars). `HeatMap`: a 2D object (a YODA `Histo2D` or `Estimate2D`), the default for one: a page per point of the batch, `<batch>/<object>/<point>`, coloured by value with its scale on the right (labels from the `.plot`, `ZLabel` and `LogZ` too; no ratio, data or voiding), in `heat.map`. A 1D object cannot be a HeatMap, a 2D object neither a Hist1D nor a Scatter2D, nor in an overlay.

### `name`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

An overlay's page file stem, a merged figure's folder. A defined figure takes none: its pages are the objects' own.

### `objects`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

Matched against the short name (`d04-x01-y01`), the option-free path or a variant's path. A glob matching no object of the points is an error, at the plot stage.

### `view`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

A view figure's: the folder `statistics/[<set>/]views/<view>/`, its files (each figure and its CSV) copied into `plots/<plot set>/<name>/`, byte for byte (round 50, I4). A view the set has not drawn is said, and the figure fails.

### `stats`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

A view figure's stat set (default: the one its plot set reads: its `stats`, its namesake, else all)

### `weight`

| Type | Default | Acceptable |
|---|---|---|
| number | — | at least 0 |

The weight of this figure's pages in a point's loss (default: 1, or [ranking].weights')

### `op`

| Type | Default | Acceptable |
|---|---|---|
| string | — | `"ratio"`, `"difference"`, `"sum"`, `"projection-x"`, `"projection-y"` |

A derived figure's: `ratio`, `difference`, `sum` (two objects), `projection-x`, `projection-y` (one)

### `x`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

A scan figure's quantity (a numeric curve axis) and number (`sigma`, `entries`, `integral`, `mean`, `bin:N`); `sigma` and `entries` need no object.

### `y`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

A scan figure's quantity (a numeric curve axis) and number (`sigma`, `entries`, `integral`, `mean`, `bin:N`); `sigma` and `entries` need no object.

### `pages`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

A sheet's: the drawn pages whose names (`18x275/d02-x01-y01`, `*/eta_algorithms`) the globs match (by their names in each set), in the globs' order, tiled `columns` wide into `plots/<set>/sheets/<name>.pdf` and `.png`, each pad the page as it was drawn alone (pdflatex places the PDFs as vectors, a PNG where a page has no PDF; the `.png` is that PDF rendered by pdftoppm). A sheet takes no page keys (its pages' figures set those); a glob naming no page fails the sheet.

### `columns`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 1 |

A sheet's: the drawn pages whose names (`18x275/d02-x01-y01`, `*/eta_algorithms`) the globs match (by their names in each set), in the globs' order, tiled `columns` wide into `plots/<set>/sheets/<name>.pdf` and `.png`, each pad the page as it was drawn alone (pdflatex places the PDFs as vectors, a PNG where a page has no PDF; the `.png` is that PDF rendered by pdftoppm). A sheet takes no page keys (its pages' figures set those); a glob naming no page fails the sheet.

### `over`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

A merged figure's: curve axes of the configuration (swept, not `plot_points`, not combined), checked at plan time; it may not also `band` them.

### `configurations`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

A compare figure's, two or more, in curve order; one at least of this file. `"<A>/<E>:<cfg>"` names a configuration of another errand file: its points (as its last job left them) are curves beside this file's, labelled `<its errand> <its folder>` by default and by its own quantities; its page axes must have this file's tags. The pages are this errand's (`<E>/compare/<name>/`), drawn by this errand's plot stage or `heimdall plot`

### `labels`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

An overlay's: one legend label per object; a compare figure's: one per configuration (default: each configuration's `folder`)

## `[plot.across_from]`

[`runs`](#runs) · [`prefer`](#prefer) · [`ignore`](#ignore)

### `runs`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | `["*"]` | — |

The Runs drawn together, by globs of their folders beside the document (`["04_*", "0[5-7]_*"]`); every Run by default.

### `prefer`

| Type | Default | Acceptable |
|---|---|---|
| string | `"last"` | `"last"`, `"all"` |

A point two Runs have (every quantity's tag, the event count and the Run's mark and labels the same, the ignored quantities aside): `"last"` draws it from the later Run that completed it, and says so; `"all"` keeps both. Runs of different marks never stand for each other.

### `ignore`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

Quantities of the Runs (or `"@events"`) that are no axis across them: an ignored quantity never pages a set or tells its curves apart, and never keeps two Runs' points apart (with `prefer = "last"` the later stands for both, unless their marks differ). It must hold one value within each Run, else the drawing is refused, naming the Run and its values; its value stays each point's, so a page text that cites it (`{q:generator}`) shows it when the page's curves share it. A name no Run has is refused.

# `[stats]`

[`sets`](#sets-1) · [`compute`](#compute) · [`objects`](#objects-2) · [`reference`](#reference) · [`normalise`](#normalise-1) · [`void_empty`](#void_empty-1) · [`min_entries`](#min_entries-1) · [`auto_range`](#auto_range-1) · [`range_pad`](#range_pad-1) · [`metrics`](#metrics) · [`summary`](#summary) · [`best_n`](#best_n) · [`formats`](#formats-1) · [`landscape`](#landscape) · [`landscape_map`](#landscape_map) · [`centres`](#centres) · [`lens`](#lens) · [`lenses`](#lenses) · [`observables`](#observables)

## `sets`

| Type | Default | Acceptable |
|---|---|---|
| list of strings or tables or table | — | — |

A stat set is apart from every plot set: `where` (a filter, as a plot set's: { pdf = "NNPDF*" }), `objects` (globs, or a table glob → weight), `groups` (name → globs: a group's weight split over its members), `lens` (a name of [stats.lenses]), `coverage` ("any"), `within` (the quantities it ranks inside), `ranking` (laid over [ranking]), `analyses`, `views` (the views drawn: a list of ids replacing the defaults, or "+id" and "-id" editing them; docs/reference/views.md), `look`, and `like = "plot:<set>"` (that plot set's points and reference). `all` is always there: every point, every observable, the default lens. Written as a list, it names the sets computed: a plot set's name there that is no stat set is refused (round 50), naming `[stats.sets.<name>] like = "plot:<name>"` and forge/rewrites/stats_forms.py, which writes it. Every name is checked as the stage is listed: a quantity the Run does not vary, a tag no point has, a group naming no observable, a lens not declared, a `within` or `like` naming nothing, each refused naming its key.

## `compute`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The stat sets computed, when [stats.sets] declares them (default: every one, `all` too)

## `objects`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The objects measured: globs of their short names (d01-*) or YODA paths (default: the pages')

## `reference`

| Type | Default | Acceptable |
|---|---|---|
| string or table | — | `"data"`, `"curves"` |

`"data"` (the default): the mapped data where a page has it, else the page's first curve; `"curves"`: each page's first curve, data or not; a filter, `{ generator = "py8", pdf = "NNPDF23lo" }`, names the reference curve on every page (moved first), data or not.

## `normalise`

| Type | Default | Acceptable |
|---|---|---|
| string or true or false | — | `"area"`, `"data"`, `false` |

As [plot.curves].normalise, for the metrics: "area" compares shapes alone, "data" each curve at the data's area.

## `void_empty`

| Type | Default | Acceptable |
|---|---|---|
| true or false | — | — |

As [plot.curves].void_empty, for the metrics.

## `min_entries`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 0 |

As [plot.curves].min_entries, for the metrics.

## `auto_range`

| Type | Default | Acceptable |
|---|---|---|
| true or false | — | — |

As [plot.axes].auto_range, for the metrics.

## `range_pad`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 0 |

As [plot.axes].range_pad, for the metrics.

## `metrics`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

Ids from `heimdall utils explain ranking`; each becomes a column of statistics.csv and is described in statistics.json. A metric not in the list is not computed; `[ranking].metrics` ranks by a metric that is.

## `summary`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

The summary is the documents engine's `summary` preset (framework/documents/presets/summary.toml), results first, the method last. `drop = ["pages"]` leaves a section out, `add` and `include` bring one in (`{ section = "<id>", part = "<part>", after = "<id>" }`), `order` puts parts first, and `[stats.summary.layout]` sets the paper, the engine (lualatex, or pdflatex), the numbering, the contents' depth. Every key is checked as the errand is read, a typo refused naming the key.

## `best_n`

| Type | Default | Acceptable |
|---|---|---|
| integer | `5` | at least 1 |

For each quantity the ranked points vary and each of its values, its best points by loss (not vetoed), with their loss and their rank on the leaderboard: a view of the ranking, nothing new computed.

## `formats`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | `"default"` | `"png"`, `"pdf"`, `"svg"` |

- `"default"`: the layer below's value, as if left out

Round 41: stats' drawings take their formats from `[stats]`, not `[plot]`; left `default`, they are `[plot.output] formats` as before.

## `landscape`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `true` | — |

Round 44 retired the tuning landscape into the `duet` view (docs/reference/views.md): each pair of the quantities a set varies as a heat grid of its strata's losses, each value's best, mean and worst at the sides, shown on the summary's web page as the landscapes were. A set's old landscape/ is removed, said; setting the key is said once a run.

## `landscape_map`

| Type | Default | Acceptable |
|---|---|---|
| string or list | `"viridis_r"` | — |

A colour map, as `heat.map` takes one (design plan 21): the lowest loss, the best, at the map's start (`viridis`'s dark end; `viridis_r` puts it at the bright one). Over `[stats.scale.kind.loss] map` for `duet` (its overview too), `duet_matrix` and `duet_slices` (round 44); a new map draws those views again, nothing else.

## `centres`

| Type | Default | Acceptable |
|---|---|---|
| string | `"mid"` | `"mid"`, `"barycentre"` |

Where a bin sits in x for tilt and roughness: its middle, or the centre of gravity of the reference's local exponential.

## `lens`

| Type | Default | Acceptable |
|---|---|---|
| string | `"drawn"` | — |

The lens every stat set measures through: "drawn" ([plot]'s curve keys, [stats]'s over them) or a name of [stats.lenses].

## `lenses`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

A lens is how a curve is looked at before it is measured, so a number belongs to (point, observable, lens) and never to a page. Its keys: `normalise` (false, `"area"`, `"data"`, `"reference"`, `"first"`); `window` (`"reference"`: the reference's filled bins, `pad` of its bins either side; `"full"`; or `[lo, hi]`); `pad`; `void_empty`; `min_entries`; `reference` (`"data"`, `"point:<selector>"`: one point by its name, a glob or `quantity=tag` pairs, or `"none"`); `fallback` (a filter, `{ generator = "py8" }`, naming the one point compared with where an observable has no data; without one, the set's ensemble, shown and never in a cost); `rebin` (`"exact"`: a reference bin compared where the curve's bins tile it; `"nested"`: also where the reference's tile a coarser curve bin; never interpolated, the bins neither covers left out and counted); `logx`; `centres` (as `[stats] centres`). The drawn lens takes `[plot]`'s `curves.normalise`, `void_empty`, `min_entries`, `axes.auto_range` (its window `"reference"`, else `"full"`) and `range_pad` (its `pad`), `[stats]`'s same-named keys over them.

## `observables`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

A region's name holds an `@`; its `object` is one object of the Run (its name, or `<analysis>/<object>` where two analyses share it; naming none or several is refused as the stage is listed); its `window`, `[lo, hi]`, is laid over the lens's. The store keeps it apart from its object.

# `[ranking]`

[`metrics`](#metrics-1) · [`cost`](#cost) · [`thresholds`](#thresholds) · [`weights`](#weights) · [`weights_by`](#weights_by) · [`over_metrics`](#over_metrics) · [`over_categories`](#over_categories) · [`over_objects`](#over_objects) · [`category_weights`](#category_weights) · [`priors`](#priors) · [`stratum_weights`](#stratum_weights) · [`objects_by`](#objects_by) · [`debias`](#debias) · [`by`](#by) · [`baseline`](#baseline) · [`veto_loss`](#veto_loss) · [`gates`](#gates) · [`aggregate`](#aggregate) · [`trim`](#trim) · [`trim_min`](#trim_min) · [`bootstrap`](#bootstrap) · [`dominated`](#dominated) · [`head_to_head`](#head_to_head) · [`detail`](#detail)

## `metrics`

| Type | Default | Acceptable |
|---|---|---|
| list of strings or table | — | — |

A metric is scored through its category: a page's loss is the RMS over categories of the (weighted) RMS of its metrics' costs, so four accuracy metrics weigh one category and not four.

## `cost`

| Type | Default | Acceptable |
|---|---|---|
| string | `"thresholds"` | `"thresholds"`, `"median"`, `"mad"`, `"minmax"`, `"surprisal"` |

`thresholds`: 0 at or under `good`, 1 at `bad`, linear beyond; the same whatever else is in the pool, so losses compare across Runs. `median`, `mad`, `minmax`, `surprisal` divide by, or scale to, the pool of curves on the page: adding a curve changes the others' losses.

## `thresholds`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

{ id = [good, bad] }: thresholds over the registry's, in the metric's scored unit.

## `weights`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

{ "d01-*" = 2 }: page weights by object glob (precedence: a figure's weight, a set's weights, these, 1)

## `weights_by`

| Type | Default | Acceptable |
|---|---|---|
| string | `"equal"` | `"equal"`, `"critic"` |

Equal metric weights, or CRITIC's (by contrast and independence; needs many curves)

## `over_metrics`

| Type | Default | Acceptable |
|---|---|---|
| string | `"rms"` | — |

The chain's first mean: a category's metric costs, each weighted by [ranking] metrics (a mean from `heimdall utils explain ranking`)

## `over_categories`

| Type | Default | Acceptable |
|---|---|---|
| string | `"rms"` | — |

The chain's second mean: an observable's category costs, each weighted by category_weights.

## `over_objects`

| Type | Default | Acceptable |
|---|---|---|
| string | `"rms"` | — |

The chain's last mean: a point's observable losses, each weighted by the set's objects and groups, else [ranking] weights.

## `category_weights`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

{ compatibility = 2 }: a category's weight in over_categories (default 1)

## `priors`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

{ pdf = { NNPDF23lo = 2 } }: a point's weight where points are averaged (the marginals), never in its own loss.

## `stratum_weights`

| Type | Default | Acceptable |
|---|---|---|
| string | `"peer"` | `"peer"`, `"points"` |

A marginal's peer groups: each once (peer), or each by its points.

## `objects_by`

| Type | Default | Acceptable |
|---|---|---|
| string | `"equal"` | `"equal"`, `"decorrelated"` |

Decorrelated: an observable's weight over its summed |ρ| (Spearman, over points) with the others.

## `debias`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

Each metric with a fixed null (χ²/ndf, the pulls) shown less it beside its value; never in a cost.

## `by`

| Type | Default | Acceptable |
|---|---|---|
| string or list of strings | — | — |

The quantities a marginal is made for (a quantity of the sweep, or generator, pdf, …); default: every varied one.

## `baseline`

| Type | Default | Acceptable |
|---|---|---|
| string or table | — | — |

The point every loss is also shown against: a point name, or a filter { pdf = "NNPDF23lo" }.

## `veto_loss`

| Type | Default | Acceptable |
|---|---|---|
| number | — | at least 0 |

A page whose loss is above this fails, as a gate's page does, and vetoes its point (default: none)

## `gates`

| Type | Default | Acceptable |
|---|---|---|
| true or false or list of strings | `false` | — |

The integrity gates, opt-in: false (none: a bad page is penalised through its cost), true (every gate metric: peak_bin_ratio, yield_sign) or a list of them; a page that fails one vetoes its point, ranked after every point that passes.

## `aggregate`

| Type | Default | Acceptable |
|---|---|---|
| string | `"rms"` | `"rms"`, `"fisher"`, `"topsis"`, `"promethee"`, `"cct"`, `"tippett"` |

How metrics and pages combine: RMS over categories (default), or Fisher's combined probability, TOPSIS, PROMETHEE, the Cauchy combination (cct: safe under correlation) or Tippett's least p (Šidák-corrected); cct and tippett only over metrics with a null (chi2_ndf, chi2_sigma, tail_excess_sigma), refused otherwise.

## `trim`

| Type | Default | Acceptable |
|---|---|---|
| number | `0.2` | at least 0 |

A marginal's trim α: ⌊α n⌋ values off each end of its trimmed means, at least one once there are trim_min (under 0.5)

## `trim_min`

| Type | Default | Acceptable |
|---|---|---|
| integer | `5` | at least 0 |

A marginal's trimmed means trim nothing below this many values, and its record says so; 0 trims from three.

## `bootstrap`

| Type | Default | Acceptable |
|---|---|---|
| integer | `200` | at least 20 |

Robustness' resamples of a set's observables, each ranked again: a point's median rank, its 16–84 % ranks and P(rank 1); seeded by the set's numbers stamp.

## `dominated`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

Add a column marking a point that another beats on every category.

## `head_to_head`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The pages the summary plays as matches, each pair of curves: "<stratum>/<object>" (an object of a stratum, by its short name; a set with no `within` has the stratum "", so "/<object>"), or "all" for every page; default: none.

## `detail`

| Type | Default | Acceptable |
|---|---|---|
| true or false | `false` | — |

The summary's per-metric sections, each after its category's: a metric's ranking, its strata against its curves and its object table (a report section naming a metric draws that metric's alone)
