---
id: live-stats-sets
summary: stats decoupled from plot sets: lenses, references and the page-free measure; a number belongs to (point, observable, lens)
affects: plots-statistics, plots-summary, ranking, errand-file, plot-stage, stages, run-flow, plots, plots-across, plots-figures, data-model, engine, extending
issue: none
---

# Stats' numbers, decoupled (live)

Round 42 builds design 20's R42, phases 1–4. Drawing as jobs is [drawing](drawing.md)'s, the stamps [stamps](stamps.md)', the store, the Run table and older folders [stats-store](stats-store.md)'s.

## Now holds

- **A lens** (`framework/stats/lens.py`, P1.3): how a curve is looked at before it is measured. Its keys: `normalise`, `window` (`"reference"`, the reference's filled bins with `pad` of its bins either side; `"full"`; or `[lo, hi]`), `pad`, `void_empty`, `min_entries`, `reference` (`"data"`, `"point:<selector>"`, `"none"`), `fallback` (a filter naming one point), `rebin` (`"exact"`, `"nested"`), `logx`, `centres`. It has no stack (C5). `Lens.of(stats, plot)` makes the default, `drawn`, from `[plot]`'s `curves.normalise`, `void_empty`, `min_entries`, `axes.auto_range` (window `"reference"`, else `"full"`) and `range_pad` (its `pad`), each unset one its schema default (`auto_range` true), `[stats]`'s same-named keys over them; `[stats] lens` names the lens every set uses, `[stats.lenses.<name>]` lays a table over `drawn`. A wrong key or value is refused naming it. `Lens.key` is the sha256 of what it does, its name left out.
- **`[stats] centres` is read** (E6): into the lens, for `tilt` and `log_ratio_roughness`'s `centres_mode`.
- **A reference** (`framework/stats/reference.py`, P1.3): resolved per observable to an identity, `data:<file>#<path>` (the Run's data map), `point:<name>` (the lens's `point:<selector>`: a name, a glob or `quantity=tag` pairs; or, where there is no data, its `fallback` filter) or `ensemble:<set>` (no data, no fallback: set-level, a diagnostic, never in a cost), with a sha256 over its bins. A selector matching no point or several is refused, naming it and the points. The runner hands it the data map and the points' tags: the stats package reads no runner module.
- **`measure(series, reference, lens)`** (`framework/plot/engine/measure.py`, P1.2): the page's transforms in the page's order on one curve and its reference alone: voids (over the curve and a point reference; data never voided), the data aligned to the curve, the normalisation, the window, then `stats.statistics`. Its numbers do not depend on what else a page holds (C2). With the page's span as its window and the page's keys, it gives every golden page's measured bins to the bit (`tests/runner/test_measure.py`). `rebin = "nested"` also compares a reference finer than the curve, summed onto the curve's bins; a reference bin in the window that no rule covers, or data alignment drops, is counted in `Statistics.left_out`, never interpolated.
- **An observable** is an object of the Run, named by its YODA path without the leading `/` (`ana/d01-x01-y01`), `[stats] objects`' globs choosing among them; or a region, `[stats.observables]`' `"<name>@<region>" = { object = "<object>", window = [lo, hi] }` (P2.2): the object cut to the window, laid over the lens's, measured and kept as an observable of its own. A region naming no object of the Run or several is refused.
- **Stat sets** (`framework/stats/spec.py`, `measures.stat_sets`, `set_members`, `set_lens`, P3.1): `[stats.sets.<name>]`, apart from every plot set: `where` (a filter as a plot set's, read by `sweep_sets.resolve`: tags, globs, `!tag`, bundles), `objects` (globs, or glob → weight), `groups` (a group's weight split over its members, `spec.group_weights`), `lens`, `coverage`, `within`, `ranking`, `analyses`, `views`, `look`, `like = "plot:<set>"` (that plot set's points, by `sweep_sets.set_batches`; its `reference` filter the lens's fallback). `all` is always there. `[stats] sets` written as a list names the sets computed: a plot set's name there that is no stat set is refused naming `[stats.sets.<name>] like = "plot:<name>"` (round 50: [stats-forms](stats-forms.md)); as a table it declares sets, and `[stats] compute` chooses among them. Each name is checked as the stage is listed (a quantity the Run does not vary, a tag no point has, a group naming no observable, an undeclared lens, a `within` or `like` naming nothing), each refusal naming its key.
- **The cube and the ensemble** (`framework/stats/cube.py`, P3.2): `cube_of` makes a set's `values[P, O, M]` (NaN where absent) from the store's entries for its points and observables, each intrinsic metric from an entry's measured bins, with `point_values`, `weights` and each observable's reference. An observable with no data and no fallback is compared with the set's **ensemble**: per bin, the median of the set's other points (at least 3 a bin, else the bin is out and counted in `ensemble_out`), its error their MAD × 1.4826 (`MAD_NORMAL`, σ for a normal spread); its metrics go into `ensemble_values`, never into `values`. With fewer than 4 points there is no ensemble, said. An observable whose points' totals have Sarle's bimodality coefficient above 5/9 is warned of. The store keeps a set-level entry's curve as the lens shapes it, for this.
- **The stage** (`runner/measure.py`, P3.3): stats runs before plot (`stages.STAGES`: pre, points, combine, post, stats, plot, report; `--stages` lists them in any order, the runner runs them in this one). It resolves each set's lens, runs the store's pass, writes the Run tables, then for each set its rows, cube and tables in `statistics/<set>/`: `statistics.csv` format 4 (a row per point and observable that has numbers: `page` and `object` the observable, `cell` empty, `curve` and `point` the point, `reference` its identity; ranked by `ranking.rank`), `statistics.json`, `best_by_value.csv`, `observables/<observable>.csv` (an observable's leaderboard, where `pages/` was) and `set.json` (its spec, lens, references, counts, the ensemble's numbers and warnings). Its stamp is the set's spec, lens key and its entries' measurement keys: a plot set added or removed changes no byte of `statistics/`. Plot sets are not measured; `fits.csv` is plot's ([fits](fits.md)). `[stats] reference = "curves"` compares each observable with the set's first point, as a page's first curve was; `[stats] reference` naming a point does so through the lens's fallback. An observable with no data and no fallback is in `set.json`'s ensemble, no row (K6). A `statistics.csv` of an older format is measured again once. `--plan` says each set's points, lens and its points measured, and kept or measured with the reason. A report's stats and bars sections read a stat set: `all` where they name none.
- **A set's drawings** (P3.4): its views (round 44: [views](views.md)), the landscape among them as `duet`; the summary from the set's tables and views, laid out by its questions ([views](views.md#now-holds), V561). A report's bars section shows the set's `strata` view (round 50, [bars-end](bars-end.md); before it, a bar graph an observable under `statistics/<set>/bars/` and a table an observable in a report). A reference is read on a figure or in a report as `stats.reference.shown` says (`data (<file>)`, a point's name, `the ensemble of <set>`); the tables keep its identity whole.
- **The ranking** of a set: the chain, its weights, coverage, `within` and the record, in [stats-chain](stats-chain.md).
- **The analyses** of a ranked set, their registry and tables, in [stats-analyses](stats-analyses.md).

## Words

| word | means |
|---|---|
| observable | one object across points (`ana/d01-x01-y01`), with its reference and window |
| lens | how a curve is shaped before it is measured: its x span, normalisation, centres |
| stat set | the points and observables a ranking reads (`[stats.sets.<name>]`), apart from any plot set |
| stratum | the points at fixed values of some quantities |
| peer group | a point's stratum with every other quantity fixed |
| slice | a stratum's curves on one observable |
| section | a value's points across the other quantities (a profile's, a duet's axis) |
| series | a point's curves |
| Y over X | "over series" (a mean of its points' losses) and "over curves" (of all its curves at once) agree only when each series has as many curves, which coverage `any` breaks: the record says which |

## Decisions

- **V547** A number belongs to (point, observable, lens), measured from the curve and its reference alone, never from a page's span or its mates. Supersedes V160 (a curve's numbers as its page draws it, over the page's x span). Gave up: a page's numbers equal to its table's where page-mates widen the span.
- **V549** Stat sets are apart from plot sets, and stats runs before plot (A3): the implicit `all`, `[stats.sets.<name>]`, `like` a bridge to a plot set's points; `[stats] sets` is a list (the sets computed) or a table (the sets declared, `[stats] compute` choosing). Gave up: `[stats] sets` as both the names computed and the tables, which one TOML key cannot hold (R42 asked both).
- **V550** The ensemble is a set's diagnostic: a leave-one-out median of its other points, its metrics shown and never in a cost or a loss (K6, I7). Gave up: ranking an observable with no data at all.

## Stable pages need

- `plots-statistics`: lenses, references and the measure; `[stats] centres` read.
- `errand-file`: `[stats] lens`, `[stats.lenses]`, `[stats.observables]`, `[stats.sets]`, `[stats] compute` (generated from the schema).
- `runner`: `measures.py` beside `measure.py` (its row written; its page at its cap).
- `plots-summary`: the detail tables' median ([stats-analyses](stats-analyses.md)).
- `ranking`: the chain ([stats-chain](stats-chain.md)).
- `plot-stage`, `stages`, `run-flow`: stats runs before plot, a stage of its own; a stop reaches its drawing.
- `plots`, `plots-across`, `plots-figures`, `data-model`: a plot set is measured no more.
- `engine`, `extending`: `engine/measure.py` and `engine/stats.py` measure a curve against its reference under a lens, not over a page's span (V547); the summary's tables read the engine's values.
