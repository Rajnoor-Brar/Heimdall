---
id: plots-statistics
summary: a Run's numbers: observables, lenses and references, the measurement store, stat sets, when they are measured, statistics.csv and its sidecar, the analyses, the views, the metrics
code: framework/stats/, framework/runner/statstable.py, framework/runner/measure.py, framework/runner/measures.py, framework/presets/default.toml, framework/plot/engine/measure.py, framework/plot/figures/views.py, framework/schema/views.toml
---

# Statistics

A Run's numbers are measured once a point and observable, apart from what any page draws, and ranked a **stat set** at a time. Plot pages read them from their set; they never measure their own ([plots-figures](plots-figures.md)). The metrics a row holds: [metrics](metrics.md); how a set's rows become each point's loss and rank: [ranking](ranking.md); the document that shows them: [plots-summary](plots-summary.md); the store and the engine inside: [engine](../internals/engine.md).

## What is measured

- **An observable** is an object of the Run, named by its YODA path without the leading `/` (`ana/d01-x01-y01`); `[stats] objects` chooses among them by globs. A **region**, `[stats.observables] "<name>@<region>" = { object = "<object>", window = [lo, hi] }`, is an object cut to a window, measured as an observable of its own.
- **A lens** is how a curve is shaped before it is measured: `normalise`, `window` (`"reference"`: the reference's filled bins with `pad` bins either side; `"full"`; or `[lo, hi]`), `void_empty`, `min_entries`, `reference`, `fallback`, `rebin`, `logx`, `centres`. The default, `drawn`, takes `[plot]`'s curve and axis keys, `[stats]`'s same-named keys over them. `[stats.lenses.<name>]` lays a table over `drawn`; `[stats] lens` names the lens every set uses. A wrong key or value is refused, naming it.
- **A reference** is resolved per observable: the Run's data, else a point (the lens's `point:<selector>`: a name, a glob or `quantity=tag` pairs; or its `fallback` filter where there is no data), else the set's **ensemble**: per bin, the median of the set's other points, its error their MAD × 1.4826. An ensemble is a diagnostic, shown and never in a loss; it needs 4 points or more. A selector matching no point, or several, is refused, naming them.
- **The measure** applies a page's transforms in a page's order to one curve and its reference alone (voids, the data aligned to the curve, the normalisation, the window), so a number does not depend on what else a page holds. `rebin = "nested"` also compares a reference finer than the curve, summed onto its bins; a reference bin no rule covers is counted as left out, never interpolated.
- **The store** keeps every (point, observable, lens) measured once, a pool job a point, under `.cache/<A>/plots/<E>/<R>/measures/<lens key>/<point>.json`, each entry keyed by its bins, its reference's and the lens. A rerun measures nothing unchanged, a new point only itself; a point gone has its files removed.
- **The Run table**, `statistics/table/<lens>.csv` and its `.json`: a row a (point, observable) the store holds numbers for, with every intrinsic metric of `[stats] metrics`, and no pooled metric. It is rewritten only when a key, the metric list or the metrics' code moved.

## Stat sets

`[stats.sets.<name>]` chooses the points and observables a ranking reads, apart from every plot set. `all`, every complete point on every observable chosen, is always there.

```toml
[stats.sets.nnpdf]
where   = { pdf = "NNPDF23lo" }      # a filter, as a plot set's
objects = { "d01-*" = 2.0, "d02-*" = 1.0 }   # globs, or glob → weight
within  = ["energies"]               # ranked a stratum apart
analyses = ["marginals", "robustness"]   # narrows those computed
views    = ["+pareto", "-parallel"]  # edits the default views

[stats.sets.both]
like = "plot:both"                   # that plot set's points; its reference filter the lens's fallback
```

Its other keys: `groups` (a group's weight split over its members), `lens`, `coverage`, `ranking` (laid over `[ranking]`), `look`. `[stats] sets`, written as a table, declares sets and `[stats] compute` chooses those measured; written as a list, it names the sets measured, and a name there that is a plot set and no stat set is refused, naming `like = "plot:<name>"`. Each name a set gives is checked as the stage is listed: a quantity the Run does not vary, a tag no point has, a group naming no observable, an undeclared lens, a `within` or `like` naming nothing.

## When a set is measured

- **The stats stage** runs before plot: the stages run in the order `pre`, `points`, `combine`, `post`, `stats`, `plot`, `report`, whatever order `--stages` lists them in. A run measures unless its `stages` (`[errand] stages`, or `--stages`) leave `stats` out; `heimdall plot <AER> --stages stats,plot` measures and draws.
- **Alone:** `heimdall u-res stats <A>/<E>/<R>` measures and draws a Run's sets without its pages.
- **Kept when unchanged.** A set's `numbers/inputs.sha256`, written last, is the stamp of what its numbers are made from: its spec, its lens, each row's measurement key, its points' labels, `[stats]` but its drawing keys, `best_n`, `[ranking]` and the code that computes a table. An unchanged set keeps its numbers byte for byte and says `stats: <set>: unchanged since <when>: kept`; if only its look, formats or drawing code moved, it draws again what moved, never measuring: `… numbers unchanged since <when>; 3 view(s) and the summary drawn again (look changed: <key>)`. `--restat` measures every set whatever its stamp; `--redraw` draws every drawing again and measures nothing unchanged. Both are refused when no stats stage runs.
- **Nothing to measure:** a config read with `presets = false` and no `[stats]` of its own says `stats: nothing measured: presets = false and no [stats]`, and leaves `statistics/` as it was.
- **Older folders.** The stage removes a `statistics/<folder>/` from before stat sets that no set owns, saying so; `--plan` says `would remove`. A table of an older format is refused as it is read, saying `heimdall u-res stats <AER> --restat measures it again`; the set's next stats stage measures it again.
- **Read, not measured:** `heimdall u-res rank <A>/<E>/<R>` ranks a table already measured ([rank](rank.md)).

## A set's folder

Flat until a set of its own: with `all` alone, `statistics/numbers/`, `views/` and the summary; with `[stats.sets.<name>]`, each set's in `statistics/<set>/`, `all`'s in `all/`. The stats stage moves an older layout's folder, never measuring, said. `numbers`, `views`, `table` and the summary's names are no set's.

| File | Holds |
|---|---|
| `numbers/statistics.csv`, `.json` | a row per point and observable; its sidecar |
| `numbers/set.json` | spec, lens, references, counts, ensemble, warnings, labels |
| `numbers/<analysis>.csv` | each analysis ([below](#analyses)) |
| `numbers/costs.csv`, `explorer.json` | each cost after `over_metrics`; the chain's means and weights (`stats/explorer.py`) |
| `numbers/inputs.sha256`, `stamps.json` | the numbers' stamp, each drawing's |
| `summary.pdf`, `.html`, `explorer.html` | [plots-summary](plots-summary.md) |

## The table

`statistics.csv` has these columns first, in this order; each metric `[stats].metrics` names that is not among them follows, a column each.

| Column | Holds |
|---|---|
| `page`, `object` | the observable, and its YODA path |
| `stratum` | the point's stratum, its tags of the set's `within` quantities (`energies=5x41`); empty when the set has no `within` |
| `curve`, `point` | the point's label, as a legend would show it, and its name |
| `reference`, `is_reference` | the reference's identity: `data:<file>#<path>`, `point:<name>`, `ensemble:<set>` |
| `bins`, `area`, `area_err` | its finite bins in the window; Σ y·Δx and its error |
| `ref_area`, `cmp_area` | on the reference's bins the curve covers (the *compared bins*): each one's area there |
| `abs_area`, `yield_weighted_abs_dev` | Σ \|y − y_ref\|·Δx, and over `ref_area`: shape and normalisation both count |
| `yield_ratio`, `mean_bin_ratio`, `mean_abs_ratio_dev` | `cmp_area` / `ref_area`; the ratio's mean height; its mean distance from one |
| `chi2`, `ndf`, `chi2_ndf` | Σ (y − y_ref)² / (σ² + σ_ref²) over bins with an error, their number, the ratio |

**The sidecar.** `statistics.json` holds the table's `format` (5), the columns, and for each metric column its category, polarity and its words, scale, thresholds, whether it is scored by default, shown or a gate, its note and why its thresholds are what they are; then the `[ranking]` the table was ranked with and where each key came from, the sweep's `values` (`{point: {quantity: tag}}`), and the method record ([ranking](ranking.md#the-method-record)). A table of another format is refused as it is read.

## Analyses

Each analysis is a function of the ranked set to its tables; every one whose inputs exist is computed, and a set's `analyses` narrows them. `--plan` says a line a set; the record's Analyses stage names each one computed, what it chose, and each left out with why. A table with a point column has the point's label after it.

| Analysis | Holds |
|---|---|
| `leaderboard` | each point's rank, stratum, loss, worst observable, gate, observables n of N, `dominated` |
| `values` | each point's median over its observables of every metric; `<m> debiased` with `debias = true` |
| `observables` | point × observable loss; `observables/<o>.csv` each observable's leaderboard |
| `marginals`, `best_by_value` | each value of each quantity against its peers ([ranking](ranking.md#marginals)); each value's best points |
| `categories` | each point's cost per category and its share of the squared loss |
| `profiles/<q>` | each value of q: best, mean and worst over its points, of the loss, each category and metric |
| `duets/<q>-<r>` | each pair of values: mean, `log_mean`, best and worst loss; `.matrix` a panel a stratum of the other quantities |
| `slices/<o>` | each value's mean loss, metrics and costs on o; `slices/worst` the leader's 10 worst observables |
| `sensitivity` | each quantity's and pair's share of the ln-loss variance, by matched effects on a full grid, else type-II ANOVA |
| `correlations` | Spearman's ρ between metrics, observables and number-valued quantities, with a clustering tree |
| `robustness` | each point's rank over `[ranking] bootstrap` resamples of the observables, seeded by the set's stamp; `robustness/chains` each other chain's order against the recorded one |
| `pareto` | each point's non-dominated front over its categories' costs, a stratum apart |
| `ensemble` | each point's band depth among its stratum's curves; the least deep flagged |
| `baseline`, `head_to_head` | when `[ranking] baseline` or `head_to_head` asks ([ranking](ranking.md)) |

A mean over points (profiles, duets, slices) is weighted by the points' priors. `log_mean` is the mean of ℓ = ln(δ + L), turned back into a loss: one far-off point moves it by its ratio, not its size.

## Views

A set's figures are its **views**, each drawn from its tables and computing nothing: [the catalogue](../../reference/views.md) says each one's question, what it reads and when it is drawn. A set's `views` list replaces the defaults; `"+id"` and `"-id"` edit them; `"+metric:<metric>:<quantity>"` declares a `metric` view. A default that cannot run is left out, said why, never an error. Its spread over its strata is the `strata` view; the landscapes are the `duet` view, which `[stats] landscape` turns on or off.

A view is `views/<view>/` (colons as dashes): an image a page, `<item>[-<page>].<fmt>`; `<view>.pdf`, every page (an overview its own); `<view>.csv`, what it drew, a `page` column first, its range and notes atop. Marks are the same on every view: the best ★, the top `best_n` ○, the vetoed ×, a point the ensemble flags ◆. A figure has one colour scale over all its panels, by its kind ([plots-style](plots-style.md)).
