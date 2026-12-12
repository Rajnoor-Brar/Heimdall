# Round 42 · Statistics, decoupled from plot sets

[Plan](00_Plan.md). Source: the audit [stats](../../audits/stats/00_Index.md) (C1–C8, E1–E6, G1–G8); the developer's request of 2026-12-03 ("decouple stats and plot sets… design stats from ground up: configurability, modularity, metrics, means, visualisations, rankings, marginals, profiling, correlations, biasing and weighting"); the research note `.plans/Stat_metrics.md`. Decided through gates 1–3b (2026-12-03 and 04). Phases 1–4 written as implementation round [42](../../implementation/42_stats/00_Plan.md) on 2026-12-05 (X1); phase 5, with round 42's S-16, as round 44 (closed 2026-12-08, its record in [Notes](../../Notes.md#round-44-stats-views-2026-12-05-to-08-stages-3-to-5)); phases 6–7 are round 48, written when 44 closes (Y3); written on 2026-12-08 as round 50, 48 being taken (closed 2026-12-12, its record in [Notes](../../Notes.md#round-50-stats-on-the-plot-side-2026-12-08-to-12-stages-3-to-5)).

## What it makes

Today a number belongs to a drawn page: (plot set, batch, object, curve). After this, a number belongs to a **point on an observable, seen through a lens**, measured once per Run; a **stat set** chooses points and observables and says how to weigh and aggregate them; **analyses** turn its numbers into tables; **views** draw those tables. Plot sets only *read* numbers (a legend's metric, a rank, an outlier mark); they never shape them.

```
 YODA (a point)          reference (data, a point; the ensemble as a diagnostic)
        \                    /
         ▼                  ▼
  ┌──────────── Lens ─────────────┐   normalise · window · voids · reference · rebin   (how a curve is looked at)
  └───────────────┬───────────────┘
                  ▼
  Measurement  (point, observable, lens) → compared bins + totals     .cache/…/measures/   once a Run, incremental, in the pool
                  ▼
  Run table    (point, observable) × intrinsic metrics                statistics/table/<lens>.csv
                  ▼
  ┌────────── Stat set ───────────┐   points (where) · observables + weights + groups · lens · coverage · within
  │  Cube  P × O × M  (+ pooled metrics against this set's ensemble, diagnostic)
  │  Chain  value → cost → category → observable → point loss   (each step a mean and weights)
  │  Ranking  gates · order · ties · strata (within)
  │  Analyses  leaderboard · marginals · profiles · duets · sensitivity · correlations · robustness · pareto · …
  └───────────────┬───────────────┘                                     statistics/<set>/*.csv, set.json
                  ▼
  Views  forms and compositions (12 + 7), declared in a schema file    statistics/<set>/views/
  Documents  the summary, the explorer, the report (round 43)
                  ▲
  Plot sets  read: legend metric, rank, outlier mark, a view as a page    plots/<set>/
```

**The stage order** (A3): `pre, points, combine, post, stats, plot, report` (`schema/run.toml:180-190`). Numbers before pages: every page shows its numbers from one store; `heimdall plot` redraws without measuring; a Run can be ranked before anyone looks at a page. A page whose store is older than its points shows the numbers it has and one line a set says the store's age (V313); plot never measures.

## Decided (gates 1–3b)

**The model:**
- **A1** A number belongs to point × observable × lens.
- **A2** Stat sets under `[stats.sets.*]`, the implicit `all`, `like = "plot:X"` as a bridge.
- **A3** Stats before plot.
- **A4, K6** An observable with no data takes the ensemble as its reference, as a **diagnostic only**:
  - per bin, the leave-one-out median of the set's other points, at least 3 a bin, its error their MAD × 1.4826;
  - its metrics are computed and shown, never in a cost or a loss;
  - set-relative, so in the set's folder, never the Run table;
  - the record warns when an observable's ensemble spread is bimodal.
- **A5** Named lenses, regions as observables, a per-observable reference, a fallback point, the ensemble, and a rebin rule: `exact` (today's), `nested`; no interpolation.
- **A6** No over-groups step: a group is a weight split among its members (`w_i = W_g / n_g`). The nested and flat power means are equal at one power.
- **A7** All ten weights:
  - a bin region, a metric, a category, an observable, a group;
  - priors over quantity values, which weigh points where points are averaged, never a point's own loss;
  - stratum weights in marginals;
  - debiased values, shown beside the raw values and never in a cost;
  - automatic weights (CRITIC, decorrelation);
  - manual and automatic weights multiply.

  The record lists every non-default weight first, and robustness shows how far the order moves.
- **A8** Coverage `any`, plus the leaderboard's `observables` n of N column (Q5), and a point under N marked in the leaderboard and the record.
- **A9** Split leaderboards (`within`) only where declared.
- **A10, K1** Every analysis whose inputs exist is computed. The defaults decide what is shown. `analyses = [...]` narrows a set. `baseline` runs when one is named; `head_to_head` when observables are named. Band depth is computed by its rank formula, O(P log P · B).
- **A12** The per-page bar graphs are dropped. `[stats] bars` and `--no-stat-bars` are refused naming the change. The report's `bars` sections show the `strata` view (Q5).
- **A13** Additions (§ Phase 7). `chebyshev` is **not** added (gate 3). `cct` and `tippett` work only on metrics with a null.
- **A14** The explorer: Python writes each point's category costs per observable; the page re-weighs categories and observables. A parity test against Python runs in Node (Q7). The page says when its ranking is off the recorded one, and gives a `[stats.sets.<name>]` snippet.
- **A15, Q6** Old names are refused naming the new (V282). One rewrite script, written and tested in this round and dry-run on every work dir in `workdirs.toml` (read only; its record under `forge/`); the real run waits for the developer's separate order. Old Runs restat. Every existing set is measured once on the new stamps (R4).
- **A17, K5** Words: **observable** (the d01 across points, with its reference and window); **panel** (one graphical entity), **chart**, **heat map**; **plot set** and **stat set**; **stratum** (points at fixed values of some quantities), **peer group** (all others fixed); **slice** (a stratum's curves on one observable); **section**; **series** (a point's curves); **X-relative** ("set-relative curve cost"); "**Y over X**": "stratum loss over series" (a mean of its points' losses) and "over curves" (a mean of all its curves at once) agree only when every series has as many curves, which coverage `any` breaks, so the record says which. The split is the developer's D/L/G (data: measurements; logical: sets; graphical: views). **batch** replaces **cell** (Q1), in code and docs, one commit; no path changes. The glossary's new rows go into the round's live doc.

**The duets (K2, K3, Q3, Q3b):**
- A duet's heat map colours a cell by its stratum's mean loss (`colour = "best" | "worst"` a key). Its sides show each axis's best, mean and worst. The best point is starred, the top N ringed.
- The duet matrix has a panel per stratum of the rest R. A panel is the pair's heat grid of its points' losses. The duet is the panels' cell-wise mean.
- **Layout:**
  - |R| = 1: a row of panels;
  - |R| = 2: a grid;
  - |R| ≥ 3: **R's quantities are split between the two axes**, each axis the product of its quantities' values, choosing the split that brings both nearest to 8–12 entries. A two-quantity axis is labelled in two tiers. A quantity is averaged only when no split keeps both axes at 12 or fewer: then the one with the fewest values, said in the footer (Q3b). Example: R = {a: 3, b: 4, c: 2, d: 5} gives a × b = 12 and c × d = 10, nothing averaged.
  - Past 36 panels, more pages.
- **Strata heat maps** are coloured by cost on one scale, with the raw mean printed in the cell (Q4).

**Views:** V1–V6, V8–V12, V19–V23, V25, V26 as recommended. **V7b:** `duet_slices`, `observable_bars`, `metric` and `distribution` are on, **on the web page only**. **K11** (V27–V30): `min_spread`, defaults for stats only (plot off), centred, one ±10 % fallback.

**Packages (Q7):** scipy, pandas (in `stats/` only, imported lazily), statsmodels, Jinja2 (round 43's) into `python_packages`; nodejs into `[base.tools]`. One dry solve first: if any library would move, stop and ask. The download is named then (about 100 MB). The cube stays on numpy; the packages serve the analyses.

**Looks (S1):** a view's looks are under `[stats]` (`[stats.look]`, `[stats.forms.<form>]`, `[stats.compositions.<kind>]`, `[stats.views.<id>]`, `[stats.sets.<set>.look]`), with defaults in `framework/stats/style.toml` (round 41 § Looks). They are never read from `[plot]`. A view's formats are `[stats] formats`, its own default.

## The model

**What kind of component.** A batch stage of a local CLI: the stats stage of a run, `heimdall u-res stats`, and a read path, `heimdall u-res rank`. Deterministic, one machine, files in and files out, under the Run's drawing lock (`stages.drawing`). No network and one user, so authorization is not a question: the guards that matter are the invariants (work dirs are the user's; tests write only `forge/scratch/`). Nothing here writes outside a Run's `results/` and `.cache/`, or touches an identity.

### The data

| Entity | Is | Keyed by | Lives |
|---|---|---|---|
| **Observable** | an object, or an object cut to a window (`d01-x01-y01@tail`) | its name | config |
| **Lens** | how a curve is looked at: `normalise`, `window`, `void_empty`, `min_entries`, `reference`, `fallback`, `rebin` | its name; its content hash | `[stats.lenses.*]`; the default from `[plot]`'s curve keys, so pages and numbers agree |
| **Reference** | what a curve is compared with, resolved per observable to an identity: `data:<file>#<path>`, `point:<name>`, or `ensemble:<set>` (set-level, diagnostic, K6), with a sha256 of its bins | the identity | each measurement and table row |
| **Measurement** | the compared bins `(lo, hi, y, err, ref_y, ref_err)` and totals, 17 digits (V255) | sha256(the YODA object's bins, the reference's bins, the lens, the measure code) | `.cache/<A>/plots/<E>/<R>/measures/<lens>/<object>.json`, a point a key |
| **Run table** | a row per (point, observable): reference identity, totals, every **intrinsic** metric | lens | `statistics/table/<lens>.csv` + `.json` sidecar |
| **Stat set** | points (`where`), observables (globs, weights, groups), lens, coverage, `within`, a `[ranking]` overlay, `analyses`, `views`, its look | its name | `[stats.sets.<name>]`; resolved into `statistics/<set>/set.json` |
| **Cube** | `values[P, O, M]` (NaN where absent), with point values `{point: {quantity: tag}}` and the weights | the set | memory |
| **Chain** | the steps from value to loss, each a mean of `means.REGISTRY` and its weights | the set's `[ranking]` | `set.json`'s method record |
| **Analysis** | a pure function of the ranked cube → tables and method choices | registry id | `stats/analyses/`, writes `statistics/<set>/<id>*.csv` |
| **View** | a declaration: an analysis's tables drawn by a composition of forms | registry id | `framework/schema/views.toml` (V22), drawn by `plot/figures/forms/`, writes `statistics/<set>/views/<id>/` |

The invariants I1–I7 are [00_Plan](00_Plan.md)'s; each is a test of this round.

### What can go wrong, and what happens

| Failure | Handling |
|---|---|
| A point's YODA lacks an observable, or the engine refuses it | a NaN cell in the cube; coverage (A8) decides; the leaderboard's n of N says it; the record counts each |
| An observable has no reference under its lens | its fallback point, if the lens names one; else the ensemble, as a diagnostic only (K6): its metrics shown, never in a cost; said once per observable at `--plan` and in the record |
| A curve's binning does not match the reference's | `rebin = "exact"` (today's `ratio.rebinned`, edges equal) or `"nested"` (one binning's edges a subset of the other's); never interpolated; bins it cannot cover are left out and counted |
| A reference point not in the Run, or a filter matching two | refused at plan time, naming the filter and the points it matched |
| An ensemble with fewer than 3 other points on a bin | that bin is out, counted; fewer than 3 points at all: no ensemble for the set, said |
| An ensemble whose spread is bimodal on an observable | computed and shown, with a warning in the record (K6) |
| A measurement stopped half way | written whole and renamed (`table._whole`); the set's stamp last (V444): a torn set is measured again |
| The measure code changed | its hash is in every measurement key: stale entries are not read |
| 10⁴ points × 10³ observables | measured per point (one YODA load, every observable), as round 41's `py` jobs in its pool; the cube is 10⁷ floats a metric family (80 MB); the CSV is the cost, measured in phase 2 before anything else is chosen |
| A config naming an old form (`[stats].sets` of plot sets, `over_pages`, `over_groups`, `[stats] bars`, `class = "metric"`) | refused naming the new form (V282); the rewrite script (A15, Q6) |

### Idempotence

Content-addressed throughout. A measurement is reused when its key matches. A Run table is rewritten only when an entry or its metric list changed. A set's **numbers stamp** (its selected rows, its resolved spec and `[ranking]`, its analyses, the code) keeps its tables byte for byte; a view's **drawing stamp** is round 41's, over its resolved look, so a look change redraws without re-measuring (G5, G6). A new point measures only itself; every set holding it re-ranks (milliseconds) and redraws only the views whose tables changed. Robustness's bootstrap is seeded from the numbers stamp.

### What the user sees

- **Progress:** `measure` (points) and `rank` (sets) in the stats stage; the views' drawing in round 41's one `draw` section.
- **`--plan`:** each lens with its measurements cached or missing; each set with its points, observables, coverage, analyses and views, kept or remade and why; the default views left out and why (one varied quantity: no duet).
- **The method record** grows a stage per chain step and per analysis; every non-default weight listed first (A7). `heimdall utils explain ranking` lists metrics, means, analyses and views.

## Configuration

`[stats]` says what is measured; `[ranking]` how a set is scored (V252); a set lays its own over both. Its look is `[stats.look]` and the set's `look` table (S1), never `[plot]`'s.

```toml
[stats]
metrics  = ["chi2_sigma", "poisson_dev", …]         # intrinsic metrics in the Run table (the preset's by default)
objects  = ["d0*"]                                  # what is measured at all (default: every 1D object)
lens     = "drawn"                                  # every set's default lens
formats  = ["pdf", "png"]                           # the views' own formats, never [plot]'s

[stats.lenses.drawn]                                # the default: [plot]'s curve keys
normalise = false
window    = "reference"                             # the reference's filled bins; or [lo, hi]; or "full"
reference = "data"                                  # where there is data
fallback  = { generator = "py8", pdf = "NNPDF23lo" } # a point (a filter matching one) where there is none; else the ensemble, diagnostic
rebin     = "exact"                                 # or "nested"

[stats.observables]                                 # regions, as observables of their own
"d01-x01-y01@tail" = { object = "d01-x01-y01", window = [50.0, 1e9] }

[stats.sets.beams]                                  # independent of every plot set
where     = { generator = "py8" }                   # the plot sets' filter grammar; default every point
objects   = { "d01-*" = 1, "d01-x01-y01@tail" = 2 } # observables and their weights
groups    = { jets = ["d01-*", "d02-*"], mult = ["d05-*"] }   # a group's weight split among its members (A6)
lens      = "shape"
within    = ["energies"]                            # a leaderboard per energy, declared (A9)
coverage  = "any"                                   # the default; the n of N column says what each point has
ranking   = { over_objects = "rms", by = ["pdf", "tune"], priors = { pdf = { NNPDF23lo = 2 } } }
analyses  = ["leaderboard", "marginals", "duets", "sensitivity"]   # narrows what is computed (K1); default every one whose inputs exist
views     = ["+distribution", "-pareto"]            # adds to and takes from the defaults; a plain list replaces them

[stats.sets.beams.look]                             # this set's views only
min_spread = "2%"

[stats.sets.like_plot]
like = "plot:pdf_picks"                             # a plot set's points and reference: a bridge, nothing more
```

The implicit set **`all`** is always there: every point, every observable, the default lens. `[stats].sets` (today: which plot sets are measured) becomes which stat sets are computed, as `[plot].draw` is for pages. A plot set reads the stat set of its own name, else `all`, or the one it names: `[plot.sets.X] stats = "beams"` (F1).

## The chain

```
v[p,o,m] ──cost──▶ c[p,o,m] ──over_metrics──▶ C[p,o,k] ──over_categories──▶ L[p,o] ──over_objects──▶ L[p]
          thresholds        (within a category)        (the observable's loss)         (groups as split weights)
```

Each arrow names a mean of `means.REGISTRY` and its weights. There is no over-groups step (A6): a group of n observables with weight W gives each member W / n in `over_objects`, so at one power the nested and flat means are equal. The defaults reproduce today exactly: `cost = "thresholds"`, `over_metrics = "rms"`, `over_categories = "rms"`, `over_objects = "rms"`, no groups. Gates, `veto_loss`, ties to three figures, vetoed and broken points: as today (V276, V284, V286, V437).

**Weights, every level (A7):**

| Weight | Where | Key | Default |
|---|---|---|---|
| bin region | an observable with a window | `[stats.observables]` | none |
| metric | `over_metrics` | `[ranking] metrics` | 1 |
| category | `over_categories` | `category_weights` | 1 |
| observable | `over_objects` | the set's `objects` table, else `[ranking].weights` globs | 1 |
| group | split among members | `groups` | each group weighs as one |
| prior over values | where points are averaged (marginals, duets, profiles), never a point's own loss | `priors = { <quantity> = { <tag> = w } }` | 1 |
| stratum | marginals | `stratum_weights = "peer" \| "points"` | each peer group once (today's) |
| automatic | metrics, observables | `weights_by = "critic"`, `objects_by = "decorrelated"` (weight ÷ its summed \|ρ\| with the others over points) | off |

Manual and automatic weights multiply. **Debiased values** (`debias = true`): beside each metric in "Metric values", its value less its expectation under a true curve (`Metric.null`: 1 for χ²/ndf, the noise floor for the log deviations). Shown, never in a cost: the thresholds already absorb the null (V254). Robustness shows how far each non-default weight moves the order.

## Analyses

A registry, `stats/analyses/`, as metrics and means are: an id, what it needs, its tables, its method choices; each a pure function of the ranked cube. Every one whose inputs exist is computed (K1); `baseline` when a baseline is named, `head_to_head` when observables are.

| Id | Answers | Writes | Today |
|---|---|---|---|
| `leaderboard` | each point's loss and rank, worst observable, observables n of N | `leaderboard.csv` | yes, less n of N |
| `categories` | each point's cost per category and its share | `categories.csv` | in the summary only |
| `observables` | point × observable loss; each observable's board | `observables.csv`, `observables/<o>.csv` | `pages/<page>.csv` |
| `values` | each point's median of each metric over observables; debiased beside it when asked | `values.csv` | "Metric values" |
| `marginals` | each value's matched effect, SE, best, typical; its points' rank spread (V8); key metrics | `marginals.csv` | less the rank spread |
| `best_by_value` | each value's best N points | `best_by_value.csv` | yes |
| `profiles` | one quantity: best, mean, worst over the rest, of the loss or any category or metric (`of`), optionally `given` a value | `profiles/<q>.csv` | no |
| `duets` | a pair: each stratum's mean loss (K2), the panels per stratum of the rest (K3, Q3), each axis's section | `duets/<q>-<r>.csv`, `duets/<q>-<r>.matrix.csv` | the landscape (best a cell) |
| `slices` | per observable, each (quantity, value) slice's mean metrics, costs and loss | `slices/<o>.csv` | no |
| `sensitivity` | each quantity's share of ln-loss variance; each pair's interaction; observable × quantity shares. Matched effects on full grids, type-II ANOVA (statsmodels) where the grid is not full, said which | `sensitivity.csv`, `sensitivity_observables.csv` | no |
| `correlations` | Spearman ρ: metric × metric over (point, observable), observable × observable over points, quantity × metric; each with its n; the clustering | `correlations/*.csv` | no |
| `robustness` | bootstrap over observables (seeded, B = `[ranking].bootstrap`, 200): each point's median rank, 16–84 % interval, P(rank 1); Kendall τ under each alternative chain and each non-default weight dropped | `robustness.csv` | no |
| `pareto` | non-dominated fronts over categories (or groups) | `pareto.csv` | `dominated` flag |
| `ensemble` | per observable, the leave-one-out median band and MAD (K6); each point's band depth among the set's points, by the rank formula, O(P log P · B); the flagged | `ensemble.csv`, `ensemble/<o>.csv` | no |
| `baseline`, `head_to_head` | as today, on observables | as today | yes |

## Two drawing pipelines, one drawer

| | **Plot pipeline** | **Stats pipeline** |
|---|---|---|
| Truth | the curves (YODA) | the numbers (tables) |
| Unit | a page per (plot set, batch, observable): hundreds to thousands | a view per (stat set, view, pair or observable): tens |
| Shaped by | legibility: 4–7 curves a chart, ratio pads, a HEP look | the question: heat grids, intervals, matrices |
| Looks | `[plot]`, `plot/style/base.toml` | `[stats]`, `framework/stats/style.toml` (round 41 § Looks) |
| Output | `plots/<plot set>/` | `statistics/<stat set>/views/`, the documents |

Both end in round 41's job graph: a document with every number computed, drawn in the one pool, the same bytes for the same document (V492). The dependency is one way, **stats → plot**: a page reads numbers from the store and never measures; a stat set never reads a page.

| # | Friction | Resolution |
|---|---|---|
| F1 | A page shows numbers (legend metric, rank; `plot._rows_with`, `plot._page_ranks`, `plot.py:56-80`) | looked up by (point, observable) in the plot set's stat set (its own name, else `all`, else `stats = "<set>"`); the entry names the lens when the page draws otherwise |
| F2 | The `metric` figure class is a plot figure of numbers (V312, `plot.metric_pages`) | a view, `metric`, under `[stats]`; `class = "metric"` refused naming it |
| F3 | Stale numbers on fresh pages | a page whose point is missing from the store shows "–", and one line a set says so (V313); never a silent mix |
| F4 | Re-ranking redraws pages | a page's drawing stamp holds the numbers it shows (round 41, G7 after a round of stats) |
| F5 | Two looks | one vocabulary, each owner's values (S1); a view's keys checked as a page's are |
| F6 | Formats and workers | `[stats] formats` is stats' own; `[plot] workers` bounds every drawing (D2) |
| F7 | Merging points into one curve | one implementation, one cache: a stat set's `merge` uses the plot sets' files |
| F8 | The filter grammar | shared, not copied: `where`, bundles, tags and globs mean the same in both |
| F9 | Failure isolation | a failed stat set leaves pages drawn with "–"; a failed page leaves the numbers; each stage's exit code its own |
| F10 | The lock | the same drawing lock, around stats then plot (V314) |
| F11 | Where to look | a Run index linking both trees (round 43); each page links the stat set it reads, each view the plot sets that read it |
| F12 | The report | a section names a plot set (pages, compare) or a stat set (views, tables); `bars` sections show `strata` (A12) |
| F13 | V160: the number is the page's | reversed: the number is the lens's; a decision note says so, superseding V160 |

The cost of the split: a page drawn normalised and a set measured unnormalised disagree; F1 names the lens, and the default lens is `[plot]`'s own keys, so by default they agree.

## Packages

| Package | For | Verdict |
|---|---|---|
| scipy | Spearman, Kendall τ; χ² and γ tails (replacing `ranking._gammaincc`, `:152`); `anderson_ksamp`; `wasserstein_distance` (`w1_shift`); hierarchical clustering | yes |
| pandas | the long table (point, observable, metric, value, a column per quantity): strata, sections and slices are `groupby` | yes, in `stats/` only, imported lazily (`test_imports`) |
| statsmodels | `sensitivity` where the grid is not full: type-II ANOVA of ln loss, interactions included | yes |
| nodejs | the explorer's parity test (A14) | yes, `[base.tools]` |
| xarray, pyarrow, numba | a labelled cube, parquet, speed | no: pandas and numpy cover it; nothing measured slow |

Replacing `_gammaincc` may move `surprisal` costs in the last bits: the byte-equal chain test uses `cost = "thresholds"`, which does not touch it, and `surprisal` gets a tolerance test at 1e-12.

## Views

### Heat grids, not contours, by default (K7)

A heat map over two quantities is a **heat grid**: a cell per sampled pair of values, coloured by its number, a hatched cell where no point has the pair. A sweep is discrete; filled contours colour space nobody computed, and today's `tricontourf` on a Delaunay triangulation draws ridges that are the triangulation's. Cells span midpoints between neighbouring values (a log axis when a quantity spans more than a factor 100; words take equal slots); a cell's value is printed up to 12 × 12. `main = "contour"` draws the `contour` form instead (both axes numeric, else refused), the samples layered on; `lines = true` layers contour lines at 1.5× and 2× the best. A heat matrix is always a grid. Supersedes V504's triangulation.

### Forms and compositions (K8)

A **form** is a way of drawing a table: it takes rows and an **encoding** (which column is x, y, colour, text, group) and knows nothing of statistics. A **view** is a question: the analysis tables it reads, a **composition** of forms with their encodings, a default selection, its colour scale by the number's kind, and the places it goes. Views are data in `framework/schema/views.toml` (V11, V22), from which the reference docs are generated; the drawer implements the forms, each tested once on fixtures.

| # | Form | Draws | Encoding | Options |
|---|---|---|---|---|
| 1 | `grid` | a cell per (row, column), coloured, its value printed when legible; hatched where missing | row, column, colour, text | clustered order, column groups |
| 2 | `contour` | a field between samples: bands, lines or both; never past the outer samples; holes masked | x, y (numbers), value | fill, lines, levels; bilinear on the sample mesh, Delaunay only for scattered samples, said |
| 3 | `table` | rows × columns of text, formats, the marks; shading by kind optional | columns, row order | sort, the cut rule (25 rows and every vetoed), shading |
| 4 | `bars` | a bar per row from a baseline | row, length, segment or group | stacked, grouped, signed, top N, cap ▸, orientation |
| 5 | `intervals` | a dot and its range per row, a second thinner range, sections, a reference line | row, section, centre, low, high, second low, second high | log axis, reference value |
| 6 | `lines` | series over an ordered axis, markers, a band | x, y, series, band | dash per series (never colour alone), log axes |
| 7 | `steps` | a binned series: a level across each bin, errors, a band | bin low, high, value, error, series | ratio, normalised, error style, threshold lines |
| 8 | `scatter` | a mark per row, error bars, a subset joined | x, y, class, errors, join order | step or straight join, a reference line |
| 9 | `axes` | a polyline per row across k axes, each its own scale | the axes, colour | brushing (explorer), axis order |
| 10 | `dots` | every value of a row as a dot, swarmed or jittered; a median tick or box | row, value, class | swarm or jitter, box |
| 11 | `tiles` | headline numbers with label and note | label, value, note | — |
| 12 | `tree` | a dendrogram | parent, child, height | — |

`contour` is the only form that computes anything; a histogram's bins are counted by the analysis and drawn as `steps` (V16).

| # | Composition | Combines |
|---|---|---|
| 1 | `layer` | forms over the same axes, in order |
| 2 | `sides` | forms on a main form's edges, each sharing the axis it touches |
| 3 | `facets` | a panel per stratum of one quantity, or rows × columns for two, or the axis-split of Q3; one scale; more pages past 36 |
| 4 | `repeat` | one form over a list of encodings; pairs as a triangle |
| 5 | `concat` | independent panels, no axis shared |
| 6 | `split` | one file per item: observable, pair, metric, flagged curve |
| 7 | `link` | the explorer only: views sharing one selection |

Not supported, each with its reason in the docs: pie and donut, radar, 3D surfaces, violin, insets, dual y-axes, Sankey and network.

### Rules every view keeps

- **It draws a table and computes nothing** (I4). Every image has its CSV beside it, the grid or rows as drawn, and the colour range in its header.
- **Marks:** the best point ★, the top `best_n` ringed, vetoed ×, flagged outliers ◆; the same in every view.
- **Colour scales by the number's kind**, each a look in `framework/stats/style.toml`: loss sequential (low bright), log past a factor 100; cost from 0 (good) with 1 (bad) marked, capped at 3 with an arrow; correlation diverging, −1 to 1; share 0 to 1. One scale across a composition's panels.
- **Quantities by their labels** ([R40](R40_legend.md) § Quantity labels): axes (with the unit), tiers, sections, panel titles and footers; slugs only in file names and CSV columns.
- **It says what it drew:** a title, the stat set and lens in its footer, a short "Made by" (the chain, the means, the weights not at 1), in full in the summary.
- **Files:** `statistics/<set>/views/<view>/<name>.<fmt>`, in `[stats] formats`, drawn as round 41's jobs, bounded by `[plot] workers` (V26). `--plan` gives a time budget; the web page loads `strata` images lazily.
- **matplotlib** through `Figure` and `FigureCanvasAgg`, compositions on `subplot_mosaic` with the constrained layout; no `mplhep` (V20). Forms are tested by their encoded table and drawn structure (artists, axes, marks), with a handful of reference images at most (V25).

### A colour scale's least spread (K11)

A colour scale stretches the values' least to greatest over the whole map, so 98.14 and 98.15 take its two ends. **`min_spread`** floors the range:
- an absolute number (`0.5`: the scale spans at least 0.5), or a percentage of the larger end's magnitude, `max(|lo|, |hi|)` (`"1%"`);
- a narrower range is widened to the floor, **centred** on the values' midpoint (V29); a wider one is untouched;
- clipped to the kind: a loss or cost never below 0, a share within 0–1 (the range shifts instead); a diverging scale widens symmetrically about its centre;
- on a log scale a percentage only, read as a factor; an absolute value refused at `check`, naming the key;
- a shared scale takes the union of its panels' values, then the floor;
- a widened scale says so: its colour bar shows the widened range, the footer a line ("colour scale widened to its least spread, 0.98 = 1 % of 98.15; the values span 0.01"), the CSV header the range; contour levels are cut on the widened range.

| `min_spread` | Range | 98.14 and 98.15 fall at |
|---|---|---|
| off | 98.14 – 98.15 | 0.00 and 1.00 |
| `0.5` | 97.895 – 98.395 | 0.49 and 0.51 |
| `"1%"` | 97.654 – 98.636 | 0.495 and 0.505 |

**One function, `scale.range_of(values, kind, min_spread, log)`**, replacing the three today (checked 2026-12-04), each min → max with its own rule when the values are equal:

| Where | Scale | All equal, today | After (V30) |
|---|---|---|---|
| `plot/mpl/backend.py:885` `_heatmap` | a page's heat map (`[heat] map`) | ±10 % | ±10 % |
| `backend.py:408` `_sweep_scale` | a sweep's curves by value | ±1 | ±10 % |
| `plot/figures/landscape.py:33` `_norm` | the landscape's losses | +1 | ±10 % (the landscape becomes `duet`) |

The explorer's JS holds the same rule, held to the Python by the parity test.

**Where it is set**, the most specific winning (round 41's `look.resolve`):
- **stats:** `framework/stats/style.toml`'s `[scale]` and `[scale.kind.<kind>]` → `[stats.look]` → `[stats.forms.<form>]` → `[stats.compositions.<kind>]` → `[stats.views.<id>]` → the work dir's and machine's `style.toml` `[stats]` branch → `[stats.sets.<set>.look]`. Defaults (V28): loss `"1%"`, share `0.05`, cost `0.1`.
- **plot:** `[heat] min_spread`, `[curves] min_spread` in `base.toml` and its layers; default off, so today's pages keep their bytes.

A look, not a statistic: it is in a view's drawing stamp, never the numbers stamp or the method record.

### The catalogue

**On:** drawn by default. **Where:** S the summary (PDF and web page), H the web page only, R the default report, E the explorer, P reachable from plot sets. Counts for a set varying Q quantities over O observables.

| View | Shows | Built from | Reads | On | Where | Count |
|---|---|---|---|---|---|---|
| `leaderboard` | a bar a point (top 25, every vetoed), its loss as a stack of its category shares | `bars`, stacked | leaderboard, categories | yes | S R E | 1 |
| `ranks` | each point's median rank, 16–84 % interval, P(rank 1) | `intervals` | robustness | yes | S E | 1 |
| `pareto` | two categories (or groups) as axes, points by front, the first joined | layer: `scatter` + join | pareto | yes | S | per pair named; default the two largest shares |
| `forest` | each value's matched effect × vs peers ± SE, sections by quantity | `intervals` | marginals | in `marginals` | S R | 1 |
| `rank_spread` | each value's points' ranks: median, 16–84 %, best and worst; every rank as dots beneath | `intervals` + layer `dots` | marginals | in `marginals` | S R | 1 |
| `marginals` | `forest` and `rank_spread` on shared rows (V10) | sides | marginals | yes | S R | 1 |
| `parallel` | an axis per varied quantity, then the loss; a line a point, coloured by loss, top N on top | `axes` | leaderboard, values | Q ≥ 3 | S E | 1 |
| `duet` | a pair's heat grid, a cell its stratum's mean loss; each axis's best, mean, worst at the sides (K2) | sides: `grid` + `lines` top + `lines` right; split per pair | duets | yes | S R E | Q(Q−1)/2 |
| `duet_matrix` | a panel per stratum of the rest, laid out by Q3 | facets of `grid` | duets | yes | S (H past 12 panels) | Q(Q−1)/2 |
| `duet_overview` | every pair's duet small, as a triangle | repeat of `duet` | duets | Q ≥ 3 | S | 1 |
| `profile` | one quantity: best, mean, worst loss per value | `lines` | profiles | yes | S | Q |
| `sensitivity` | observable × quantity shares as a grid, the set's shares as bars on top (V12) | sides: `grid` + `bars` | sensitivity | yes | S | 1 |
| `strata` | per observable: rows every (quantity, value) by section, columns the metrics by category, their costs and the loss; a cell the slice's mean cost, the raw mean printed (Q4) | `grid`, column groups | slices | yes | S (the 10 where the leader is worst), H all, R, P | O |
| `correlations` | metric × metric and observable × observable, clustered, each with its tree | concat of sides: `grid` + `tree` | correlations | yes | S | 2 |
| `consensus` | a flagged observable's curves as ratios to the ensemble median, the band, the outliers coloured (K6) | layer: `steps` over a band; split | ensemble | flagged only | S H P | flagged |
| `duet_slices` | the duet matrix with a curve's loss on one observable | facets of `grid` | duets, observables | **web page only** (V7b) | H | Q(Q−1)/2 × O named |
| `observable_bars` | per observable, its top N points' loss, best first | `bars` | observables | **web page only** | H P | O |
| `metric` | one metric over a quantity's values, a line per stratum of the rest (F2) | `lines` | values | **web page only**, as declared | H P | as declared |
| `distribution` | a metric over the set's points, binned, its thresholds marked | `steps` | values | **web page only** | H | per metric |

A set's `views = [...]` replaces the defaults; `["+distribution", "-pareto"]` adds and takes. A default view whose analysis cannot run (one varied quantity: no duet; no ensemble: no consensus) is left out with one line in `--plan` and the record, never an error.

### Where they are used

- **The summary** (round 43 builds the document; this round gives it the views and tables), a section a question:
  1. the facts as `tiles`, and "How the numbers are made";
  2. **Who is best:** `leaderboard`, its table, `ranks`;
  3. **Marginals:** `marginals` and its tables, `parallel`, `profile`, `duet_overview`, `duet`, `duet_matrix`, `sensitivity`, best by value;
  4. **Where it goes wrong:** `strata`, `consensus`;
  5. **Trade-offs:** `pareto`, `correlations`;
  6. the web page's own views at the end of their section.

  The PDF holds what fits A4 and stays legible (V283's cut rule); the web page holds all, each image linked to its file and CSV.
- **The report:** `[[report.section]] stats = [...]` names views and tables by id from a stat set (`stat_set`, default `all`). The default preset's Leaderboard section shows `leaderboard`, `duet` and `strata`; a new Marginals section `marginals` and its tables; a `bars` section `strata` (A12).
- **The explorer** (round 43): `leaderboard`, `parallel` (brushable), `duet` and each observable's board redraw live from the category costs per (point, observable) (V5); the rest as recorded images, marked so.
- **Plot side** (V4): pages read numbers (F1) and may draw a view; never the reverse.

  | Feature | Key | Default |
  |---|---|---|
  | Legend numbers | `legend.metric = "<metric>" \| "rank" \| "loss"` | off |
  | Outlier mark | `legend.flag = true`: ◆ after an entry the ensemble flags on this observable | on |
  | Order and highlight by rank | `curves.order = "rank"`, `curves.highlight = N` | off |
  | A view as a page | `[plot.figures.<f>] class = "view"`, `view = "<id>"`, `stats = "<set>"` | off |

  These are plot's looks, under `[plot.legend]` and `[plot.curves]`, though they read stats' numbers.

## Steps (the round's outline; sized by files touched)

Seven phases, each closing audit findings. A milestone is a checkpoint (A16): its state and what to look at are written in the round's notes for the developer, and the round goes on. Each is re-verified against the code round 41 leaves when this round is written in full (R5).

### Phase 1 · Lenses and measurements (closes C2, C3 with phase 2, C5, C8; I-155's cause)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| S-1 | Packages: scipy, pandas, statsmodels, Jinja2 into `python_packages`; nodejs into `[base.tools]`. A dry solve first; any library moving stops and asks; the download named (about 100 MB) and asked | S | the dry solve's list; after the order, `import scipy, pandas, statsmodels, jinja2` and `node --version` in the stack | round 41 closed |
| S-2 | `plot/engine/measure.py`: `measure(series, reference, lens) -> Statistics`, page-free; reuses `load`, `transform`, `ratio.rebinned`, `stats.statistics`; never imports `page.py` | M | a test (the C2 closer): one observable measured beside two different page-mates gives byte-identical bins; a lens equal to a page's gives the page's `measured` bins to 17 digits | S-1 |
| S-3 | `stats/lens.py` (`Lens`, frozen; `Lens.of(table, plot)`; `Lens.key`) and `stats/reference.py` (data, point, none; ensemble marked set-level); `rebin = "exact" \| "nested"` | S | unit tests: each reference kind resolved; a filter matching two points refused naming them; nested edges rebinned, others refused | S-2 |
| S-4 | `runner/measures.py`, the store: a point's YODA read once for every observable, as round 41's `py` jobs; reuse by key; the YODA sha cached by (path, size, mtime) | M | a rerun measures nothing; a new point measures only itself; a changed measure code re-measures all | S-3 |
| S-5 | Observables as regions (`[stats.observables]`) | XS | a windowed observable measured as any, its bins only the window's | S-4 |

**Milestone:** on a copy of a real study's work dir in `forge/scratch/`: every (point, object) measured once; a CSV of the differences from today's `statistics.csv`, each explained by span (C2) or reference (C3).

### Phase 2 · The Run table, stat sets, the cube (closes C1, C4, C6, C7; E2's root)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| S-6 | The Run table, `statistics/table/<lens>.csv`, format 4, its sidecar; `stats/table.py` without page columns | S | written only when an entry or the metric list changed; its size on 10⁴ × 10³ measured and written down | S-4 |
| S-7 | `stats/spec.py`: `StatSet` from `[stats.sets.*]`, `where` shared with `sweep_sets`, the implicit `all`, `like = "plot:<name>"`; checked at plan time as plot sets are | M | each refusal names its key: an unknown quantity, a tag no value has, a group naming no observable, an undeclared lens | S-6 |
| S-8 | `stats/cube.py`: the cube from the rows a set selects; the ensemble (leave-one-out median, MAD × 1.4826, ≥ 3 a bin, bimodal warning) and pooled metrics here (I7) | M | a built cube's ensemble equals a hand computation; an observable with no data gets ensemble metrics and none in its cost | S-7 |
| S-9 | The stage: resolve lenses → measure → Run tables → per set: cube → rank → analyses → views → stamp. Plot sets no longer measured: `measure.measured`, `STATS_PAGE_KEYS` and the stats page documents go. `--plan` per lens and per set | M | a set no plot set has is ranked; adding or removing a plot set changes no byte of `statistics/`; a point in two batches is once in `all`'s leaderboard (C7) | S-8 |

**Milestone:** a real study's copy ranked by `all` and by one new set, written for the developer to look at.

### Phase 3 · The chain and the ranking, split (closes E1, E3, E4, E5; G5)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| S-10 | `stats/chain.py`: cost → `over_metrics` → `over_categories` → `over_objects`, vectorised; groups as split weights (A6); every weight of A7; manual × automatic | M | on cube data where today's pages and observables coincide, the default chain's losses equal `ranking.rank`'s to the last bit (the old function kept in the test until phase 6); a group test: nested and flat equal at one power | S-9 |
| S-11 | Coverage `any` and the n of N column (A8); `within` strata (A9); `_flat` and its label rule gone (I-155 closed) | S | a point missing observables ranked and marked; a `within` set gives a board per stratum | S-10 |
| S-12 | `ranking.py` cut by job: `settings.py`, `chain.py`, `order.py` (gates, vetoes, ties, strata), `method.py`, `ranking.py` (under 300 lines) | M | the fast suite unchanged; no file over 300 lines | S-11 |
| S-13 | The record: a stage per chain step, every non-default weight listed first; priors, stratum weights, debiased values | S | the record test extended: every `[ranking]` and set key that moves a number moves the record | S-12 |

### Phase 4 · Analyses (closes G1, G2, G3, G4, G6, G8's front; I-156's cause)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| S-14 | `stats/analyses/`: `Analysis(id, needs, run) -> Result(tables, choices)`; ported with numbers unchanged: `leaderboard`, `values`, `marginals`, `best_by_value`, `observables`, `baseline`, `head_to_head` | M | byte-equal tables to today's on the fixture Runs | S-13 |
| S-15 | New: `categories`, `profiles`, `duets` (K2, K3, the Q3 axis split, Q3b), `slices`, rank spread in `marginals` | M | known answers on built cubes: the duet is its matrix's cell-wise mean; R = {3, 4, 2, 5} splits 12 × 10 with nothing averaged; a split that cannot fit averages the smallest and says so | S-14 |
| S-16 | New: `sensitivity` (matched effects; ANOVA where the grid is not full), `correlations`, `robustness`, `pareto`, `ensemble` (band depth by ranks) | M | a quantity that alone moves the loss has S ≈ 1; duplicated observables ρ = 1; a point best on every resample P(rank 1) = 1; a planted outlier the least depth; band depth by ranks equals the pairwise formula on a small set | S-14 |
| S-17 | The summary's detail tables read `values` and `categories` (I-156 closed) | XS | the summary's tests | S-15 |

**Milestone:** one real study's tables, written for the developer to read.

### Phase 5 · Forms, views, the least spread (closes G7)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| S-18 | `scale.range_of` (K11) and its looks in `stats/style.toml` and `base.toml` (plot off); `_heatmap`, `_sweep_scale`, the landscape on it (V30) | S | the worked table's numbers; clipping per kind; a log scale refuses an absolute value at `check`; plot pages' bytes unchanged but where all values are equal in a sweep | S-17 |
| S-19 | The 12 forms and 7 compositions, `plot/figures/forms/` | M | per form: its encoded table and drawn structure on fixtures; twice the same bytes | S-18 |
| S-20 | `framework/schema/views.toml`: the catalogue as data; reference docs generated from it; `views = [...]` with `+`/`-`; defaults left out with a line | M | every catalogue view drawn from a built set; generated docs match; a default that cannot run is named in `--plan` | S-19 |
| S-21 | Views as round 41's jobs, their drawing stamps over the resolved look | S | a look change redraws only the views it touches and re-measures nothing | S-20 |

**Milestone:** one set's views, written for the developer to read.

### Phase 6 · The plot side, commands, migration (the round's close)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| S-22 | Plot reads numbers: legend metric and rank from the plot set's stat set (F1); outlier mark; order and highlight by rank; `class = "view"`; the `metric` class refused naming the view (F2) | M | a page's legend number equals its set's table's; "–" and the one line when a point is missing (F3) | S-21 |
| S-23 | The page bar graphs removed (A12): `[stats] bars` and `--no-stat-bars` refused naming the change; the report's `bars` sections show `strata` | S | refusal tests; the report preset's tests | S-22 |
| S-24 | `heimdall u-res rank`: `--set`, `--by`, `--baseline`, `--within`, `--analysis`, `--json`; `--by-page` → `--by-observable`; Runs together | S | command tests | S-22 |
| S-25 | `cell` → `batch` in code and docs (Q1), one commit, no path changes | M | the fast suite; a grep finds `cell` only where it means a grid cell | S-24 |
| S-26 | The rewrite script (A15, Q6), outside the package, under work.md § Rewriting a work dir: reads `heimdall runs` first and refuses a live run; refuses an unparsable file; rewrites keys, never prose; backs up what it writes; its record named by time; `--verify` | M | tests on fixture configs of every old form; then a dry run on every work dir in `workdirs.toml`, read only, its records under `forge/`, shown to the developer. The real run only on the developer's order | S-23 |
| S-27 | Docs: the live doc `live-stats-sets` (the glossary's new words, F13's decision note superseding V160); reference pages regenerated | S | `test_docs`; `heimdall docs --drift` names nothing unexplained | S-26 |
| S-28 | The fast suite, then the slow suite, each alone, `taskset -c 0-5 nice -n 10`; every existing set measured once on the new stamps (R4), on the developer's order for work dirs | S | both suites pass; the measuring's record | S-27 |

### Phase 7 · Metrics and aggregates (A13)

Each opt-in, a registry entry with category, polarity, thresholds and their why (V254's method: draws of a true curve as noisy as its reference), a note on what it is blind to, and a test on a built spectrum.

| Id | Kind | Category | What it adds | Verified when |
|---|---|---|---|---|
| `w1_shift` | metric | similarity | Wasserstein-1 between the normalised shapes over the window's width: a horizontal displacement | a shifted copy gives the shift over the width |
| `runs_z` | metric | defects | Wald–Wolfowitz runs of the residual signs, as z | alternating residuals at its bound |
| `bump_z` | metric | defects | the largest excess over any run of bins, Poisson-tailed, with the trials factor | one planted bump past bad, the rest within good |
| `band_depth` | pooled metric | quality | modified band depth among the set's points (S-8's path) | the planted outlier lowest |
| `cct`, `tippett` | aggregate | — | p-value fusion safe under correlation, and the single-worst flag, beside `fisher`; only on metrics with a null, else refused | on a built cube, the order each must give |

`chebyshev` is not added (gate 3).

## Not yet specified

- **V7b's scope:** which observables `duet_slices` draws by default on the web page (the named ones, or the 10 where the leader is worst); `distribution` for every metric or the set's ranking metrics; `metric` only as declared. Settled when phase 5 is written in full.
- **The interaction estimate** where a pair profile has empty strata: said "not estimable" with why, or ANOVA's; chosen at S-16 against a real study's sparse sweep.
- **The Run table's size** at 10⁴ × 10³: CSV kept, or a second format. Measured at S-6 before anything else is chosen.
- **User-declared views** (`[stats.views.<name>]` composing forms over a named table): waits until asked for (V11).
