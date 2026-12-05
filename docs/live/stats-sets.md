---
id: live-stats-sets
summary: stats decoupled from plot sets: lenses, references and the page-free measure; a number belongs to (point, observable, lens)
affects: plots-statistics, plots-summary, ranking, errand-file, plot-stage
issue: I-155
---

# Stats' numbers, decoupled (live)

Round 42 builds design 20's R42, phases 1–4. Drawing as jobs is [drawing](drawing.md)'s, the stamps [stamps](stamps.md)'.

## Now holds

- **A lens** (`framework/stats/lens.py`, P1.3): how a curve is looked at before it is measured. Its keys: `normalise`, `window` (`"reference"`, the reference's filled bins with `pad` of its bins either side; `"full"`; or `[lo, hi]`), `pad`, `void_empty`, `min_entries`, `reference` (`"data"`, `"point:<selector>"`, `"none"`), `fallback` (a filter naming one point), `rebin` (`"exact"`, `"nested"`), `logx`, `centres`. It has no stack (C5). `Lens.of(stats, plot)` makes the default, `drawn`, from `[plot]`'s `curves.normalise`, `void_empty`, `min_entries`, `axes.auto_range` (window `"reference"`, else `"full"`) and `range_pad` (its `pad`), each unset one its schema default (`auto_range` true), `[stats]`'s same-named keys over them; `[stats] lens` names the lens every set uses, `[stats.lenses.<name>]` lays a table over `drawn`. A wrong key or value is refused naming it. `Lens.key` is the sha256 of what it does, its name left out.
- **`[stats] centres` is read** (E6): into the lens, for `tilt` and `log_ratio_roughness`'s `centres_mode`.
- **A reference** (`framework/stats/reference.py`, P1.3): resolved per observable to an identity, `data:<file>#<path>` (the Run's data map), `point:<name>` (the lens's `point:<selector>`: a name, a glob or `quantity=tag` pairs; or, where there is no data, its `fallback` filter) or `ensemble:<set>` (no data, no fallback: set-level, a diagnostic, never in a cost), with a sha256 over its bins. A selector matching no point or several is refused, naming it and the points. The runner hands it the data map and the points' tags: the stats package reads no runner module.
- **`measure(series, reference, lens)`** (`framework/plot/engine/measure.py`, P1.2): the page's transforms in the page's order on one curve and its reference alone: voids (over the curve and a point reference; data never voided), the data aligned to the curve, the normalisation, the window, then `stats.statistics`. Its numbers do not depend on what else a page holds (C2). With the page's span as its window and the page's keys, it gives every golden page's measured bins to the bit (`tests/runner/test_measure.py`). `rebin = "nested"` also compares a reference finer than the curve, summed onto the curve's bins; a reference bin in the window that no rule covers, or data alignment drops, is counted in `Statistics.left_out`, never interpolated.
- **The measurement store** (`framework/runner/measures.py`, P2.1): every (point, observable, lens) measured once, one pool job a point (group `measure`): the job reads the point's YODA once and writes `.cache/<A>/plots/<E>/<R>/measures/<lens key>/<point>.json`, a file a lens, whole. An observable's entry is keyed by sha256 of its bins, its reference's identity and bins, the lens key and the measure code (`measures.CODE`), and holds its `Statistics` at 17 digits, or `missing` (the point lacks the object), `refused: <why>`, or `set_level` (its reference is the ensemble). The pass's stamps keep a point whose YODA (its sha256 cached by size and mtime in `measures/yoda.json`), references, lenses, observables and code are unchanged: a rerun measures nothing, a new point only itself, a changed code every point; a point gone has its files removed. One worker or six write the same bytes. References are resolved before any job, so a selector naming no point or several is refused as the pass is listed.
- **An observable** is an object of the Run, named by its YODA path without the leading `/` (`ana/d01-x01-y01`), `[stats] objects`' globs choosing among them; or a region, `[stats.observables]`' `"<name>@<region>" = { object = "<object>", window = [lo, hi] }` (P2.2): the object cut to the window, laid over the lens's, measured and kept as an observable of its own. A region naming no object of the Run or several is refused.
- **The Run table** (`stats.table.write_run`, `measures.table`, P2.3): `statistics/table/<lens>.csv` and `<lens>.json`, a row per (point, observable) the store holds numbers for: `point`, `observable`, `reference` (its identity), `reference_sha`, `bins`, `left_out`, the totals, then each intrinsic metric of `[stats] metrics`, computed from its measured bins; a pooled metric (`consensus_dev`) is never there (I7). No `page`, no `cell`. Its sidecar holds format 4, the lens, the columns, the metrics and each row's measurement key: the table is rewritten only when a key or the metric list moved, else left with its mtime. `stats.table.read_run` reads it back exactly; another format is refused. A Run of 10⁴ points × 10³ observables would be about 5.3 GB: an open issue.

## Decisions

- **V547** A number belongs to (point, observable, lens), measured from the curve and its reference alone, never from a page's span or its mates. Supersedes V160 (a curve's numbers as its page draws it, over the page's x span). Gave up: a page's numbers equal to its table's where page-mates widen the span.
- **V548** One measurement per (point, observable, lens), content-addressed by what it is made from, measured as one pool job a point; the Run table holds intrinsic metrics only. Gave up: measuring a page's curves where the page is read, beside its drawing.

## Stable pages need

- `plots-statistics`: lenses, references and the measure; `[stats] centres` read.
- `errand-file`: `[stats] lens`, `[stats.lenses]`, `[stats.observables]` (generated from the schema).
- `runner`: `measures.py` beside `measure.py` (its row written; its page at its cap).
