---
id: live-stats-sets
summary: stats decoupled from plot sets: lenses, references and the page-free measure; a number belongs to (point, observable, lens)
affects: plots-statistics, plots-summary, ranking, errand-file, plot-stage
issue: I-155
---

# Stats' numbers, decoupled (live)

Round 42 builds design 20's R42, phases 1–4. Drawing as jobs is [drawing](drawing.md)'s, the stamps [stamps](stamps.md)'.

## Now holds

- **A lens** (`framework/stats/lens.py`, P1.3): how a curve is looked at before it is measured. Its keys: `normalise`, `window` (`"reference"`, the reference's filled bins with `pad` of its bins either side; `"full"`; or `[lo, hi]`), `pad`, `void_empty`, `min_entries`, `reference` (`"data"`, `"point:<selector>"`, `"none"`), `fallback` (a filter naming one point), `rebin` (`"exact"`, `"nested"`), `logx`, `centres`. It has no stack (C5). `Lens.of(stats, plot)` makes the default, `drawn`, from `[plot]`'s `curves.normalise`, `void_empty`, `min_entries`, `axes.auto_range` (window `"reference"`, else `"full"`) and `range_pad` (its `pad`), `[stats]`'s same-named keys over them; `[stats] lens` names the lens every set uses, `[stats.lenses.<name>]` lays a table over `drawn`. A wrong key or value is refused naming it. `Lens.key` is the sha256 of what it does, its name left out.
- **`[stats] centres` is read** (E6): into the lens, for `tilt` and `log_ratio_roughness`'s `centres_mode`.
- **A reference** (`framework/stats/reference.py`, P1.3): resolved per observable to an identity, `data:<file>#<path>` (the Run's data map), `point:<name>` (the lens's `point:<selector>`: a name, a glob or `quantity=tag` pairs; or, where there is no data, its `fallback` filter) or `ensemble:<set>` (no data, no fallback: set-level, a diagnostic, never in a cost), with a sha256 over its bins. A selector matching no point or several is refused, naming it and the points. The runner hands it the data map and the points' tags: the stats package reads no runner module.
- **`measure(series, reference, lens)`** (`framework/plot/engine/measure.py`, P1.2): the page's transforms in the page's order on one curve and its reference alone: voids (over the curve and a point reference; data never voided), the data aligned to the curve, the normalisation, the window, then `stats.statistics`. Its numbers do not depend on what else a page holds (C2). With the page's span as its window and the page's keys, it gives every golden page's measured bins to the bit (`tests/runner/test_measure.py`). `rebin = "nested"` also compares a reference finer than the curve, summed onto the curve's bins; a reference bin in the window that no rule covers, or data alignment drops, is counted in `Statistics.left_out`, never interpolated.

## Decisions

- **V547** A number belongs to (point, observable, lens), measured from the curve and its reference alone, never from a page's span or its mates. Supersedes V160 (a curve's numbers as its page draws it, over the page's x span). Gave up: a page's numbers equal to its table's where page-mates widen the span.

## Stable pages need

- `plots-statistics`: lenses, references and the measure; `[stats] centres` read.
- `errand-file`: `[stats] lens`, `[stats.lenses]` (generated from the schema).
