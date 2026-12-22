---
id: plots-sets
summary: pages of chosen points: the totality set, named sets with page axes and curve groups, where, a list of pages, derived axes, looks, short forms, split
code: framework/core/errand/sweep.py, framework/plots/plot.py, framework/plots/plotdoc.py, framework/core/errand/derived.py
---

# Sets: pages of chosen points

Run once, then page the points as you like. A set is a folder of pages, `plots/<set>/<batch>/`; its pages' numbers come from a stat set ([below](#numbers)). Write one against the real points with `heimdall plot <A>/<E>/<R> --plan` (or `--with <A>/<E> --plan`, the errand file's sets), which prints each set's cells and curves without drawing.

**On this page:** [totality](#totality) · [Which are drawn](#which-are-drawn) · [Named sets](#named-sets) · [Numbers](#numbers) · [Derived axes](#derived-axes) · [Merging a quantity's values](#merging-a-quantitys-values) · [Looks](#looks) · [Short forms](#short-forms)

## `totality`

Every Run's document holds it first: every point. With `plot_points`, pages along them and curves along the rest. Without, curves along the axis whose number of values is in 4–7 and closest to 5 (else closest to 5; a tie goes to the quantity named first in `points`), pages along every other axis with several values. The choice is written into the document.

## Which are drawn

By default `totality` alone, with a line naming the sets left out. `[errand] draw`, or a configuration's, is a list of those it draws (`draw = ["totality", "pdf_by_generator"]`), written as `[plot].draw`; a run without the plot stage (`stages` without `plot`) draws none, its document still written. So sets are defined once, and each configuration draws those that fit it; across pages and a figure's own `sets` are drawn whatever `draw` says. `heimdall plot … --sets a,b` draws others once.

## Named sets

```toml
[plot.sets.beams]                    # a run sweeping generator × energies × events × pdf
pages  = { generator = "all", energies = ["10x20", "15x60"] }   # py8_10x20, py8_15x60, sh3_10x20, sh3_15x60
curves = { events = ["10M", "100M"], pdf = "all" }              # on each: every count × every pdf

[plot.sets.pdf_picks]
pages  = { events = "all" }          # a page per event count
curves = [                           # a list: the union, in order
  { generator = "py8", pdf = ["pdf1", "pdf2", "pdf5"] },
  { generator = "sh3", pdf = ["pdf1", "pdf3", "pdf4"] },
]
reference = { generator = "py8", pdf = "pdf1" }    # moved first: the ratio's reference without data
look      = { colour = "pdf", line = "generator" }
objects   = ["d0[1-4]-*"]            # and any [plot] page key, for this set's pages
```

- **A filter** is `{ quantity = what }`, `what` a value spec ([sweeps](sweeps.md#choosing-values)): `"all"`; a bundle's name; a tag, glob or list; `"!tag"` or `"!glob"` to leave values out; a number; `"#N"`. One table is every combination of its quantities; a list is the union, in order. A combination no point has is absent.
- **Pages:** a batch per combination, named by tags joined with `_`. With no `pages`, one batch, unless an axis the set does not name pages. `pages = "none"` says no axis pages at all: one page per object, every curve on it. A list of filters, `pages = [{ beam_e = "all" }, { beam_p = "all" }]`, makes each filter's batches in turn, a batch never twice; with `curves` left out, a batch's curves are its points, labelled by what varies among them, and sorted by those axes' values: by value when they are numbers (`E_e` 5, 9, 10, 18), else in the quantity's order. A single filter of pages keeps point order.
- **`where`** keeps the points it matches, `where = { pdf = "X", generator = "py8" }`, before `pages`, and does nothing else: no page per value, nothing in a batch's name, and its quantities do not page by themselves. A one-valued `pages` filter still names the batch.
- **Curves:** each table in turn, values as written, then point order. A point two tables match is drawn once. With no `curves`, every point of the batch. A selector with a `/` names a merged point's shard (`A/s1`, `A/*`), one without never does.
- **An axis the set does not name** with several values among its points pages too, and the stage says so: curves never quietly mix what the set did not ask for.
- **Merge:** `merge` (an entry or a list, beside `pages` and `curves`) turns a quantity's values into one curve for each combination of the other axes, so a mean can stand in for the members: see below.
- **Page keys:** a set's lay over `[plot]`'s, and a figure's over the set's: among them `titles` ([style](plots-style.md)), `axes`, `ratio` and `legend`. A set's `curves` is its curve filter, so `[plot.curves]`' keys (`band`, `between`, the look: [curves](plots-curves.md)) reach a set's pages through a figure that names it, `sets = ["<set>"]`. A set's name is its folder, so it may not be `root`, `mpl`, `yoda` or `statistics`.
- **The legend's names:** `legend.names` (in `[plot.legend]`, a set's `legend` or a figure's) names the varied quantities an entry shows. A quantity it hides that the set's look colours or dashes gets a key after the curves' entries, its label then an entry a value (`legend.key`); two curves it leaves alike, told apart only by a quantity with no look, are said once a set. The analysis's own Title and LegendTitle go to the places `titles.file_native` names, in order (`top_left`, then `right_up`, by default; `"native"` the tool's own, mkhtml's), and leave the legend.
- **Checked at plan time:** an unknown quantity, a tag no value has, a quantity in two of `where`, `pages`, `curves` and `merge` (a quantity has one role in a set), a `look` quantity that is not a curve axis.

## Numbers

A plot set measures nothing: its pages read their numbers (`legend.metric`, `legend.flag`, `curves.order = "rank"`) from a stat set ([plots-statistics](plots-statistics.md)), by point and observable. That set is the one its `stats` key names (`stats = "nnpdf"`, refused at plan time when no such stat set is declared), else the stat set of its own name, else `all`. A point the set lacks shows "–", said once a set: `plot: totality: 3 point(s) not in stat set all (measured …): shown –`. A page whose normalisation or window is not its set's lens names the lens after its number.

## Derived axes

A quantity whose values are lists (`energies = [18, 275]`) can page or colour by one part of them:

```toml
[plot.derived.beam_e]
from  = "energies"         # a quantity whose values are lists
part  = 0                  # which element, from 0
tag   = "e{}"              # Python's format of the part; left out, the part as text
label = "$E_e$ = {} GeV"   # a part's label; left out, "<axis label> = <part>"
axis_label = "$E_e$"       # the axis's own; left out, its source's label with the part

[plot.sets.by_beam]
pages  = { beam_e = "all" }
curves = { beam_p = "all" }
```

Its values are the distinct parts, in the order they first appear. It is named in a set as a quantity is, in `pages`, `curves` and `reference`, and a set that names it names its source too, so the source does not page by itself; a page's curves are labelled by the derived axes that vary on it. It is built when the plot document is read, in no identity, and written to the Run's document as a key of `[plot]`.

Refused, naming the value: a name a quantity has, a `from` that is no quantity, a value that is not a list or too short for `part`, a format that fails on a part, two parts with one tag. `[ranking].by` (and `heimdall u-res rank --by`) refuses a derived axis: marginals take the sweep's quantities. `--plan` names a set's derived axes and their sources on its line.

## Merging a quantity's values

```toml
[plot.sets.pdf_mean]
pages  = { generator = "all" }
merge  = { pdf = "all", how = "rms", band = "minmax", label = "PDF mean", tag = "pdfmean" }
```

An entry is `{ <quantity> = <what>, how, label, tag, band, settings }`; `<what>` is a filter's value. The members whose value it names become one curve for each combination of the other axes (and of what earlier entries merged), in the first member's place; a combination of one member stays that point, and members it does not name stay as they are. A quantity has one role in a set: pages, curves or merge, and a merged quantity does not page the set. A curve is named by the other axes' tags then the merge tag (default `<quantity>_merged`), labelled `<quantity>, merged` unless `label` says. Entries apply in the order written, a merge of merges weighing each inner curve equally.

- **`how`:** `"combine"` pools the statistics (rivet-merge); any other is a mean of `stats.means` taken bin by bin: a scalar mean on each bin's values, or an ensemble mean (`wasserstein`, `scale_aligned`) on the members' densities. `settings = { floor = … }` are the mean's own, refused if it takes none.
- **`band`:** `"minmax"` draws the members' lowest and highest in each bin; `"std"` the mean ± one sample standard deviation (3 members at least).
- **Only the 1D estimates every member has are merged** (not `/RAW`, `/TMP`, the counters). A binning that differs is refused, naming the object and the first edge; errors are written symmetric. A page that normalises renormalises the merged curve as any; a cross-section page never does.
- **Statistics:** a merged curve is no point of any stat set, so its legend number is "–"; a stat set ranks its members.
- **Refused at plan time:** an unknown `how`, a `band` that is not false, `"minmax"` or `"std"`, a quantity not swept, a tag that is one of the quantity's own, two entries of one quantity with one tag. `--plan` lists each merged curve with its points.

The merged files are the Run's own, `plots/<E>/<R>/sets/<name>.yoda`, rebuilt only when a member, `how`, its settings or the band changed.

## Looks

`look`'s colour quantity takes the style's palette, and its line quantity solid, dashed, dotted, dashdot (at most 4). A value keeps its look on every page of the set. With no `look`, if curves vary along two quantities and one has at most 4 values, it takes the line. `look = "palette"` turns this off. The default palette, `distinct`, has 60 colours (`plot/palettes.toml`); past its end they repeat, and the stage says so. Give a longer one: `curves.palette = ["#rrggbb", …]`.

A value in a `curves` table may carry its own look, over the set's:

```toml
curves = [
  { generator = "py8", pdf = [{ tag = "NNPDF23lo", colour = "#d62728", line = "dashed" }, "MSTW08lo"] },
  { generator = "sh3", pdf = { all = true, colours = ["#1f77b4", "#2ca02c", "#9467bd"] } },
]
```

`{ tags = …, colours, lines, widths }` is several values in order; a list of looks shorter than its values is refused. Colours are `"#rrggbb"`, or `"#rrggbbaa"` with an alpha. For a value's look across every set and Run: [plots-curves](plots-curves.md).

## Short forms

```toml
[plot]
sets  = [[1, 4, 6, 8], [1, 2, 4, 9], "all"]   # a page folder each: set1/, set2/, all/
split = 8                                     # at most 8 points a page: all-1/, all-2/, …
```

A short set is a list of selectors, one selector, or `{ name = "lo", points = [...] }`. A selector is a 1-based index, a point's name, a glob of names, any quantity's tag, `"quantity=tag"`, or `"all"`. The first named is a ratio's reference without data. On the command line: `heimdall plot <AER> --sets points=1,4,6,8` (one set of those points, in that order), or `heimdall run … -D 'plot.sets=[[1,4],"all"]'`. merged, scan and compare figures page by `plot_points` only. Folders of sets no longer drawn stay until you remove them.
