---
id: live-stats-store
summary: the measurement store, a job a point; the Run table; a statistics folder of an older format removed
affects: plots-statistics, plot-stage, data-model, engine
issue: none
---

# Stats' store and Run table (live)

Split from [stats-sets](stats-sets.md) (round 44 P0.6, its size): the store and the Run table are round 42's P2, an older folder's removal round 44's P0.3. The sets that read the store are [stats-sets](stats-sets.md)'s.

## Now holds

- **The measurement store** (`framework/runner/measures.py`, P2.1): every (point, observable, lens) measured once, one pool job a point (group `measure`): the job reads the point's YODA once and writes `.cache/<A>/plots/<E>/<R>/measures/<lens key>/<point>.json`, a file a lens, whole. An observable's entry is keyed by sha256 of its bins, its reference's identity and bins, the lens key and the measure code (`measures.CODE`: the engine's files, `stats/lens.py`, `stats/reference.py` and `runner/measure_job.py`, the job that shapes an entry; `measures.py`, the listing and the sets, is in none, round 44 P0.2), and holds its `Statistics` at 17 digits, or `missing` (the point lacks the object), `refused: <why>`, or `set_level` (its reference is the ensemble). The pass's stamps keep a point whose YODA (its sha256 cached by size and mtime in `measures/yoda.json`), references, lenses, observables and code are unchanged: a rerun measures nothing, a new point only itself, a changed code every point; a point gone has its files removed. One worker or six write the same bytes. References are resolved before any job, so a selector naming no point or several is refused as the pass is listed.
- **The Run table** (`stats.run_table.write_run`, `measures.table`, P2.3; its own module since round 44 P0.5): `statistics/table/<lens>.csv` and `<lens>.json`, a row per (point, observable) the store holds numbers for: `point`, `observable`, `reference` (its identity), `reference_sha`, `bins`, `left_out`, the totals, then each intrinsic metric of `[stats] metrics`, computed from its measured bins; a pooled metric (`consensus_dev`) is never there (I7). No `page`, no `cell`. Its sidecar holds format 4, the lens, the columns, the metrics, each row's measurement key and `code`, the sha256 of the metrics' code (`stats.run_table.RUN_CODE`: `metrics.py`, `bins.py`, `presets.py` and the table's module; round 44 P0.2): the table is rewritten only when a key, the metric list or that code moved, else left with its mtime. `stats.run_table.read_run` reads it back exactly; another format is refused. A Run of 10⁴ points × 10³ observables would be about 5.3 GB: an open issue.
- **Older folders** (round 44 P0.3, V555): after its sets are written, the stage removes each `statistics/<folder>/` whose table is of a format older than 4, that no stat set owns (`all`, `[stats.sets]`, `[stats] sets`) and that is not `table/`, saying `stats: removed statistics/totality/, a plot set's measuring from before round 42 (format 3)`; `--plan` says `would remove`. A format-4 folder no set owns is kept. Until then `heimdall u-res rank` (on stderr) and the stats-age line skip such a table: `statistics/totality/ is format 3, from before round 42: skipped (heimdall u-res stats <run> removes it)`. `rank` takes an absolute Run path.

## Decisions

- **V548** One measurement per (point, observable, lens), content-addressed by what it is made from, measured as one pool job a point; the Run table holds intrinsic metrics only. Gave up: measuring a page's curves where the page is read, beside its drawing.
- **V555** A statistics folder of an older format that no stat set owns is removed by the stage, and skipped by its readers until then (round 44 P0.3, Y2). Gave up: leaving it for `--restat`, which writes only the sets' folders, so `rank` failed on it for good.

## Stable pages need

- `plots-statistics`: the store under `.cache/…/measures/`, the Run table under `statistics/table/`, an older folder removed by the stage.
- `data-model`: a measurement's key; the Run table's sidecar.
