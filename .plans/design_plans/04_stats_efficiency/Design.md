# 04 · Design spec

## The pipeline, as checked in the code

1. `plot._draw` (`plot.py:2014`): `_with_statistics` (`:2026`) gives a page's legend numbers; `_paint` (`:1591`) runs Paint, 200 pages a process, writing each page's `<page>.toml.stats.json`.
2. `_tables` (`plot.py:1895`) per set: `_clear(numbers)` (`:1906`), then `statstable.write_set` (`statstable.py:103`), which makes the set's rows once, ranks them once, writes `statistics.csv` and its sidecar, and draws the bar graphs and the summary from that one ranking.
3. Later commands read the CSV again: `heimdall rank` (`rankcmd.py:103, 180`) and the report (`report.py:1502`).

So within one drawing, H1 (ranking once per consumer) and H6 (re-reading the table) hold only across commands and across sets. The audit found this already.

## P1 · How the profile is taken

On this machine, going light. Nothing is written into a work dir.

1. **Choose the Run:** the largest in points × pages among a real study's Runs that have statistics. Note its counts.
2. **Copy** its `results/<A>/<E>/<R>/` with links followed (`cp -rL`, since a library point is a relative link), and its plot cache under `.cache/<A>/plots/<E>/<R>/`, into `~/Himinbjorg/forge/scratch/stats-profile/`. `heimdall plot <folder>` draws a folder that holds a `plot.toml` (`cmd_plot`'s docstring, `cli.py:1855-1860`). The implementer confirms that the copy is drawn from the copy alone: no path in the document may point back into the work dir. Run `grep -r <work dir path>` on the copy, and stop if anything matches.
3. **Baseline:** sha256 of every `statistics/<set>/statistics.csv` and sidecar in the copy.
4. **Measure,** each under `taskset -c 0-5 nice -n 10`:
   - `time heimdall plot <copy> --stats-only`, with the stage lines timestamped (`ts` from moreutils, or a wrapper);
   - `python -X importtime` once;
   - `python -m cProfile -o stats.prof framework/bin/run plot <copy> --stats-only`; then `pstats` sorted by cumulative, top 40, and by call count for `ranking.rank`, `ranking.observations`, `table.read`, each metric function;
   - Paint's pass alone, with `--ranges-only` over the same page configs, timed.
5. **The store's hit rate,** with numpy alone: load every set's rows (curve, page, the hash of its measured bins from `stats.json`), and count the (page, curve) pairs whose measured bins hash equal in two or more sets.
6. **Afterwards:** the baseline's CSVs are unchanged (the profile changes nothing). Delete the copy, or keep it for P3 and say so.

## P2 · The skip

**The stamp.** `statistics/<set>/inputs.sha256`, written after a set is measured. It is the sha256 of a canonical JSON of:
- for each page of the set, in name order: the page's name and the sha256 of its `stats.json` (what Paint measured: voided, aligned and normalised bins, over the x span auto-range and gutters give);
- the errand's `[stats]` and `[ranking]` tables, and the set's own `ranking` (`statstable.own_ranking`);
- `formats_of(errand.plot)`;
- `CODE`: one sha256 over the bytes of `framework/stats/*.py`, `framework/plot/figures/bars.py`, `paper.py`, `typeset.py`, `webpage.py` and `runner/statstable.py`, in path order, computed once per process.

**Where it is checked.** In `_tables`, per set, after Paint has run and before `_clear(numbers)`: compute the stamp; if it equals the file's, say `unchanged since <mtime>: kept`, append nothing to the counts, and skip the set. Otherwise clear, measure, and write the stamp last, so a measurement stopped half way leaves no stamp and is redone.

**Always measured:** `--stats-only` (`cmd_stats`) and `--restat`. `--restat` is a new `heimdall plot` flag; as a mode, it is not a preference.

**What a skip does not cover.** A `metric` figure, which is built from the rows, reads the CSV on disk when its set was skipped: the same path as 03 step 1.2, which is reused.

**Why not hash the page configs.** A page config holds style keys (colours, titles, ranges that only show) that do not feed the numbers. Classifying them would copy Paint's rules into Python, and would drift. What Paint measured is the numbers' input, exactly.

## P3 · The fixes

Fog until P1. Each is presented with its measured saving and a byte-for-byte check, and waits for the developer's OK.

## P4 · The store

Fog until P1. Settled already, whatever its shape (audit 06): keyed by the curve's measured bins, the reference's, the metric and its settings; page-pool metrics and costs (`consensus_dev`, the `median`, `mad` and `minmax` costs) are never shared between pages; one format change serves I-155 and I-102 too; `sqlite3` is in the standard library (V1), and its locks are untrusted on a cluster's file system (I-87).
