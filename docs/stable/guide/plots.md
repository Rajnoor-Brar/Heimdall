---
id: plots
summary: how a run's pages get made, and how to get the ones you want; objects, figures, pages, batches and sets; turning plots off; a point's products; drawing elsewhere
code: framework/runner/plot.py, framework/runner/plotdoc.py, framework/runner/plot_data.py, framework/runner/cli_plot.py
---

# Plots

A run ends by drawing pages from its complete points. You often need nothing: a `[plot]` table with no figures draws every histogram of the analysis, one page per batch. An errand file with no `[plot]` draws nothing.

To redraw without running anything, use `heimdall plot`, or `heimdall run … --stages plot`. Plot settings are not part of what a point computes, so changing them never reruns a point. Every key is in the [settings reference](../../reference/settings/plot.md).

## Three words

- An **object** is data: one histogram, estimate or scatter in a point's YODA (`/ZEUS_2012_I1116258/d01-x01-y01`), one copy per point.
- A **page** is output: one drawn file, a frame with curves, a legend, perhaps a ratio pad.
- A **figure** is a recipe for pages: which objects, how the pages are built (its `class`), what is drawn (its `type`), how it looks.

`[plot].objects` is an implicit figure: every object it matches gets its own page. Declare a figure for the pages you want besides those, or instead of them.

```toml
[plot.ratio]                          # what every page shares
show = true

[plot.figures.eta_algorithms]         # one more page per batch: three objects of each point
class   = "overlay"
objects = ["d02-x01-y01", "d11-x01-y01", "d12-x01-y01"]
labels  = ["$k_{T}$", "anti-$k_{T}$", "SISCone"]
ratio.range = [0.8, 1.1]              # any key of [plot]'s tree but sets and data's file, for these pages only
```

## Batches and sets

A **batch** is a group of points that share a page folder, `plots/<set>/<batch>/`. `plot_points` on a configuration names the swept quantities that page: each combination of their values is a batch, and the other swept quantities become curves on it. A **set** chooses batches and curves by hand instead: [plots-sets](plots-sets.md). Every Run's document holds a set named `totality`, every point.

Each batch draws one page per object. A curve is a complete point, a merged point (its shards drawn when a set names them, `<point>/<shard>`), or a combined group. A point whose YODA holds several variants of an object (a swept analysis option) gives one curve per variant.

Weight variations (`/x[…]`), `/RAW`, `/TMP` and the run counters never get pages.

## In practice

```toml
[plot]
objects    = ["/photo_eic/d0*"]   # which objects get their own pages
titles     = { top_center = "{batch}" }  # placeholders cite the points
style_file = "talk"               # talk.toml beside the errand file, over the base look

[plot.output]
formats = ["pdf", "png"]

[plot.ratio]
show = true

[plot.axes]
auto_range = true                 # trim x to the filled bins …
range_pad  = 1                    # … keeping one bin either side

[plot.axes.x]
range = ["default", 100]          # keep the calculated minimum; cap the maximum

[plot.axes.y]
gutter = 0.5                      # the y axis reaches 1.5 × the largest value; "native": ROOT decides

[plot.curves]
void_empty  = true                # blank bins empty in every curve
min_entries = 10                  # blank bins fewer raw entries went into, in any curve
normalise   = "area"              # every curve, and the data, to unit area: compare shapes
```

**One tree.** `[plot]` is a tree of tables by object: `output` (the file: formats, size, font, margins), `text`, `axes` with `axes.x`, `axes.y`, `axes.z`, `curves`, `data`, `ratio`, `legend`, `heat`. A figure and a set take the same tables, over `[plot]`'s, key by key. What `framework/plot/style/base.toml` holds at a path is the look's ([style](plots-style.md)); the rest is Heimdall's.

**The order on a page:** void across the page → align the data to the MC bins → normalise → auto-range → gutters → `axes.x.range` → y-range over the visible x span → `axes.y.range` → draw. Each range end is resolved on its own: a figure's `["default", 10]` keeps `[plot]`'s minimum. Ranges only show and only cut what is drawn: statistics are taken over the range before them, and ratios from the curves' own values. Each pad cuts at its own frame, so an MC bin off the top of the main pad may still show in the ratio pad. A range leaving no increasing span, or an explicit minimum ≤ 0 on a log axis, fails that page (exit 1); a calculated range is never refused, so an empty log-y page still draws.

## What happens

1. The Run's plot document is written: `results/<A>/<E>/<R>/plot.toml`. Every drawing reads this and the records, so a run replots even after its source cards change. A point that ran with other inputs than the config now gives is drawn as recorded, and named.
2. Each complete point's pages read every YODA product it writes (`.yoda` or `.yoda.gz`), in the chain's order: one is read as it is, several are assembled into `.cache/<A>/plots/<E>/<R>/inputs/<point>.yoda`, made again when one changes, Rivet's counters from the first. An object in two products is refused, naming them; `plot_from = ["dis.yoda"]` (`[errand]` or a configuration's) names the products read, in its order, and is in no identity. A document's member names one product as `yoda`, several as `yodas`.
3. One page document is written per page, with its labels, `[plot]` values, curves, mapped data and style.
4. matplotlib draws them from the engine's numbers. A failed page is counted and the job exits 1, but the others are still drawn. Its traceback is in the record's `logs/plot/`.

## Where things go

| Tree | Holds |
|---|---|
| `results/<A>/<E>/<R>/plots/<set>/` | the pages, with an `index.html`; `results/…/plots/index.html` links them all |
| `results/<A>/<E>/<R>/statistics/<set>/` | each stat set's numbers and drawings ([plots-statistics](plots-statistics.md)); a plot set's pages read theirs from one |
| `.cache/<A>/plots/` | working files: page documents, the merged sweep, derived YODAs. `rm -rf .cache` is always safe |

Drawing a set replaces its own `plots/<set>/`; other sets' stay as they were. A plot set is not measured: the stats stage measures stat sets, before plot.

## The plot document

Every drawing reads `results/<A>/<E>/<R>/plot.toml` and the folder's `points/`, with no errand file, tool folder or stack beyond YODA's Python and matplotlib. So the folder can be copied anywhere and drawn there. It holds what the Run knows (`[source]`, `[axes]`, `[quantities.<q>]`, `[members.<point>]`), rewritten each run, and what you choose (`[plot]`, `[stats]`), written once from the errand file and then kept. **Edit it to restyle that Run alone.**

**Only what its points use.** With `[plot] only_import_used` on (the default), each write trims the config's `[plot]` to the Run (`plotdoc.trim`): `[plot.looks.<q>]` keeps the tags its points use (a quantity the document has not goes; a derived axis's stays); a set goes when a filter (`where`, `pages`, `curves`, `reference`) selects none of its points, or it or its `merge` names a quantity the document has not (`totality` never); a `curves` filter's look of a tag no point uses goes, while a `{ tags, colours }` list stays whole. `[quantities]` is not trimmed. A set `draw` names that is trimmed leaves `draw` too, said once (`… in draw select(s) none of this Run's points: left out`). A kept document gains, from the trimmed config, the looks of used values it has none for, said (`N new value(s) take their look from the config`); a look already kept is never changed, your edits included. Off, the config's whole `[plot]` is written.

A member's `choice` and `values` and `[axes].fixed` name each value by its **tag** (`pdf = "MSTW08lo"`), not its place in `[quantities.<q>].points` so the points may be reordered. A point taken out of `[quantities.<q>]` leaves the members with that value out of the drawing and the statistics, and `heimdall plot` says so once (`N member(s) left out, a value not in the document's [quantities]: …`); the others are drawn as before. The next job on the folder rewrites `[quantities]` and `[members]`, so a point taken out by hand comes back then: to leave a value out of every drawing, use a set's filter or `--points SEL`. A document that names values by place (`pdf = 2`) reads as before, a place past its list refused naming the member.

| `heimdall plot …` | Draws |
|---|---|
| `<A>/<E>/<R>`, or a path into its folder | that Run's document, as it is |
| a folder holding a `plot.toml` | that document |
| `<A>/<E>` | each of its Runs, in serial order |
| `<A>/<E>/across` | the errand's own document |

`heimdall u-res stats` takes the same targets, and `--sets`, `--restat`, `--plan`, `--head-to-head` and `--detach`. Refused: an AE with no Runs (hint `heimdall run <A>/<E> makes one`); a Run not there, `no Run <A>/<E>/<R>`, naming the nearest; a YODA or ROOT file, `not a Run` (hint `heimdall u-res overlay`). `heimdall plot` takes no CONFIG and no configuration. A Run with no plot document gets one from its snapshot, said on stderr.

- **Only the pages:** `heimdall plot` draws every page and leaves `statistics/` as it is, saying how old each set's numbers are; `--stages stats,plot` measures too, a set whose inputs are unchanged kept, and `--restat` measures every set again.
- **Elsewhere:** `heimdall plot <target> -o DIR` writes the target's document into `DIR/plot.toml`, its products by absolute path, and draws `DIR`: pages, statistics and stamps there, nothing beside the target. `DIR` is new, empty or an earlier `-o` of the same document. A member's product may be a `.root` file, its histograms and graphs read as scatters.
- **One drawing of a Run at a time:** a second is refused at once, naming the first (`heimdall runs -w N follows it`).
- **In the background:** on a terminal `heimdall plot` is a job, as a run is: `d` leaves it drawing, `--detach` starts it so, and `heimdall runs`, `watch` and `stop` see it.
- **Ending in a report:** the `report` stage (`[errand] stages` holding it, or `--stages plot,stats,report`) builds the Run's report after a whole drawing (not one narrowed by `--sets` or `--points`, nor one with a failed page).

To take the config's `[plot]` into Runs:

```bash
heimdall plot Demo/validation/04_pdf --with Demo/validation --keep style --plan   # what would change
heimdall plot Demo/validation --with Demo/validation --keep style                  # every Run of it, then drawn
```

What the Run knows is never touched. A Run whose points the config's `[plot]` cannot page is left, and said.

## Plots and statistics off

A run walks every stage but `report`, so it draws its pages and measures them. To turn them off, leave the stages out:

| For | Write |
|---|---|
| every configuration of an errand file | `[errand]` `stages = ["pre", "points", "combine", "post"]` |
| one configuration | its own `stages = [...]` |
| one job | `heimdall run … --stages pre,points,combine,post` |
| statistics alone | `stages` without `"stats"` |

`--stages` replaces the file's list for the job. The Run's plot document is still written, by the run that ends its `post` stage, and the run says `plot: not drawn (no plot stage): heimdall plot <A>/<E>/<R> draws it`.

## Labels

Titles and axis labels come from the analysis's Rivet `.plot` file, under a figure's own (`axes.x.label`, `axes.y.label`). They are LaTeX, drawn as matplotlib's mathtext. YODA's macros (`\GeV`, `\pT`) work, and `\newline` or `\\` breaks a line. The ratio pad reads `MC/Data` with data, and `Ratio` without.

More: [plots-sets](plots-sets.md), [plots-figures](plots-figures.md), [plots-data](plots-data.md), [plots-curves](plots-curves.md), [plots-style](plots-style.md), [plots-statistics](plots-statistics.md), [ranking](ranking.md), [plots-summary](plots-summary.md), [plots-across](plots-across.md), [overlay](overlay.md), [reports](reports.md).
