---
id: plot-stage
summary: the plot stage inside: members, page documents, the engine's numbers, drawing, its lock and steps, when statistics are measured or kept, what a record gives a drawing
code: framework/runner/plot.py, framework/runner/plotdoc.py, framework/runner/record.py, framework/runner/statstable.py, framework/runner/progress.py
---

# The plot stage inside

`plot.draw(errand, configuration, plans, say)` is the plot stage: a run's after its post stage, `run --stages plot`'s, and `heimdall plot`'s. It draws pages and measures nothing; the stats stage (`measure.measure`) measures after it, with the engine, and compare figures are drawn once a job (`plot.draw_compares`, after the job's last document). Its input is the points whose record is complete (`plot_data.drawable`): a plan whose `.complete` is there (any identity: one other than the plan's is drawn as recorded, and named) and whose YODA is on disk. `heimdall plot RECORD` gives it `plot_checks.Member`s instead (`plot_data.recorded`): points.json read with the snapshot's run; nothing is planned.

## Around a drawing

**One drawing of a Run at a time.** Every drawing and measuring (`heimdall plot`, `heimdall u-res stats`, a run's plot and stats stages) share `stages.on_document`, which takes the Run folder's drawing lock (`stages.drawing`): a kernel lock (`flock`) on `.drawing.lock` there, the errand folder's for `<A>/<E>/across`, once, around the plot and stats stages, never inside `plot.draw` (V314); the report stage builds after it is let go. A second drawing of the Run is refused at once, naming the holder by its `[N]` (`heimdall runs -w N follows it`) or its pid. The file holds one JSON line naming the last holder; the lock ends with its process. `--plan` and `heimdall u-res rank` take none.

**The steps.** `say` is a `progress.Reporter` ([events](events.md)): the drawing is the `plotting` stage, its steps `plot (mpl)` and `stats`, their lines labelled so (`plot (mpl): N of M page(s) drawn in K page set(s)`, `stats: statistics of …`). A run's plot stage (`draw_run`) gives the run's bus, so `heimdall runs -w` and the run log see it; `heimdall plot` in its own process prints every line.

**Ending in a report.** The `report` stage of a job (`[errand] stages` holding it, or `--stages …,report`) ends a whole drawing in the Run's report (`stages.report_after`), as the `reporting` section after `plotting` and `measuring` close, outside the lock. A drawing that failed a page or was narrowed (`--sets`, `--points`) makes none, said `report: skipped, …`; so does `--plan`. A failed report exits 1; the pages stay (V315).

## Measuring, or not

**A drawing without the stats stage** (`heimdall plot`, or `stages` without `stats`) measures nothing: `statistics/` is left byte for byte, metric figures are not drawn (they live under `statistics/<set>/figures/`, V312), and one line a set says how old its numbers are, from its `statistics.csv`'s time (V313). A page's `[plot.legend].metric` still shows its number, from the engine's (`_with_statistics`). A configuration with `presets = false` and no `[stats]` measures nothing alike (`measure.measures_nothing`, said `NOTHING_MEASURED`).

**A set whose inputs are unchanged is kept.** After a set is measured, `statistics/<set>/inputs.sha256` (`statstable.STAMP`) is written last: the stamp (`statstable.stamp_of`) of each page's name and its `stats.json`'s sha256 (none for a page the engine refused), the errand's `[stats]` and `[ranking]` and the set's `ranking`, the bar graphs' formats, and one sha256 over the statistics code (`statstable.CODE_FILES`). It hashes what the engine measured, not the YODAs or the page configs, so style alone never measures again and numbers that changed always do (V353). At the next drawing each set's stamp is computed before its folder is cleared; equal, with `statistics.csv` there, the folder is not touched and `stats: <set>: unchanged since <time>: kept` is said. The engine still reads every page; the tables, bar graphs and summary are what is saved. `--restat` measures whatever the stamp says (V354); it is refused when the job's stages have no `stats` (V355). A summary that pdflatex failed on leaves its set unstamped.

## A record is a config

`record_snapshot.record_of` finds a configuration's folder with a snapshot (`record_snapshot.write_snapshot`): the files the run read (`snapshot_files`: the errand file, its imports and report templates, base cards, filters, root style, master) and `snapshot.toml`. `cli.opened` turns it into a config for `run`, `plot` and `status`: `$HEIMDALL_CONFIGS` at its `config/`. An identity writes a path under another configs root as `{work}/configs/…` (`paths.identity_texts`), so a record's points plan to the identities they ran with.

## Steps

1. **Figures.** `plot_figures.figures(run)` reads `[plot.figures.<key>]` into `Figure`s in file order; the implicit figure is `_pages`' own. A figure carries every `page = true` key it sets; `override_of` and `chosen` resolve a key, most specific first, `"default"` keeping the value below.
2. **Members.** A page builder works on plans keyed by `point.name`, each with a YODA. Some classes build stand-in plans (`dataclasses.replace`), each YODA made once per change of its inputs, stamped by a sha256:
   - **derived** (`point_yodas`, `derive.py`): each point's YODA with `/FIGURES/<name>` appended;
   - **merged** (`_merged`): per value of the kept axes, members merged by `tools_cards.merge_files`;
   - **scan** (`_scanned`, `derive.scan_value`): a Scatter2D per value of the other curve axes;
   - **compare** (`compare_pages`): every compared configuration's members, gaining a `@configuration` axis. Another errand file's members carry their own run in `context["run"]`.
3. **Page documents** (`_pages`):
   - Objects come from `hepfiles.objects`, `objects_2d`, keyed by the option-free path, so a swept option's variants are curves on one page.
   - A declared defined figure claims its objects' pages; two claiming one object are refused.
   - A page per set, cell and object (a 2D object: per member, `_heatmap`), or per set and cell for an overlay. A compare figure's pages have no set.
   - `located` names each page, `page_settings` takes labels from the `.plot` under the figure's and `[plot]`'s values, with placeholders filled by `filler`, `_banded` folds bands. A curve names its member's `yoda`, `path`, `point` and `raw`; labels stay LaTeX. Nothing is merged into a ROOT file or converted.
4. **Draw** (`_draw`):
   - The engine's numbers for every page, in-process (`_computed`: [engine](engine.md)); a page it refuses is said failed and drawn by none.
   - `plots/<set>/` is cleared first but for an older drawing's `root/`, `mpl/` and `yoda/` (`sweep_sets.OLDER_DRAWINGS`), and `statistics/<set>/` when it is measured (`_clear`, only under `results/`).
   - matplotlib draws the pages ([drawing](plot-backends.md)). A stop names the sets whose folders were cleared and not finished (`Reporter.cleared`, V352).
   - An `index.html` per set (`write_index`), and `plots/index.html` (`write_sets_index`).
   - Sheets tile what was drawn (`figures/layout.py`). A compare figure is drawn by each of its configurations' stages once all have complete points.
   - A failed page is counted, the run exits 1, the others are drawn. A page mpl failed on leaves its traceback's digest in the record's `logs/plot/` (`plot_data.failure_log`; the folder is a ContextVar, as a sweep's runs draw on threads). `heimdall u-rec clean` keeps it.

## Cells and statistics

**Cells** (`_pages.cells`): members by their `plot_points` tags, or by `[plot].sets` (`sweep_sets.set_entries`, `sweep_sets.chosen_points`, checked at plan time by `check_figures`), each cut by `split`. merged, scan and compare figures pass `grouped=False`.

**Statistics:** the engine writes `<page>.toml.stats.json` for every page it reads. `_draw` adds a `legend_metric`'s numbers to labels before the pages are drawn; the stats stage writes each set's `statistics.csv`. Each curve in the stats.json has `"measured": [[lo, hi, y, err, ref_y, ref_err], …]`, the bins its totals were summed over, in x order (the reference's bins in the page's span where the curve covers them exactly; the curve rebinned onto them), written to 17 digits so they read back as the same doubles, NaN and inf as `null`. `framework/stats/` computes every metric from them; the totals, written to 10 digits, are measurements beside them (V477). `metric_pages` builds a metric figure's pages from those rows.

## The style

A stack of TOML layers over `framework/plot/style/base.toml`, checked against it at plan time (`check_style`, with `BOUNDS` for values no drawing can use). A key the drawer cannot honour is an error, never silently dropped: v1's `LegendXPos` was parsed and ignored ([plots-style](../guide/plots-style.md)).
