---
id: plot-stage
summary: the plot stage inside: members and their inputs, page documents and batches, the numbers a page reads from its stat set, drawing as jobs, its lock and steps
code: framework/plots/plot.py, framework/plots/plot_pages.py, framework/plots/plot_data.py, framework/plots/plotdoc.py, framework/core/tools/record.py, framework/plots/progress.py, framework/painter/draw/
---

# The plot stage inside

`plot.draw(errand, configuration, plans, say)` is the plot stage: a run's after its stats stage, `run --stages plot`'s, and `heimdall plot`'s. It draws pages and measures nothing: the stats stage (`measure.measure`, [plots-statistics](../guide/plots-statistics.md)) measures before it, and a page reads its numbers from its stat set.

Compare figures are drawn once a job (`plot.draw_compares`, after the job's last document). Its input is the points whose record is complete (`plot_data.drawable`): a plan whose `.complete` is there (any identity: one other than the plan's is drawn as recorded, and named) and whose YODA products are on disk.

A point's pages read every YODA product it writes (`.yoda`, `.yoda.gz`), in the chain's order, or those `plot_from` names; several are assembled into one file a point, `<cache>/<A>/plots/<E>/<R>/inputs/<point>.yoda` (`plot_data.assembled`), its objects in order and Rivet's counters from the first, made again when a product changes. An object in two products is refused, naming `plot_from`.

A document's member may also name a `.root`, its histograms and graphs converted into that file. `heimdall plot RECORD` gives it `plot_checks.Member`s instead (`plot_data.recorded`): points.json read with the snapshot's run; nothing is planned.

## Around a drawing

**One drawing of a Run at a time.** Every drawing and measuring (`heimdall plot`, `heimdall u-res stats`, a run's plot and stats stages) share `stages.on_document`, which takes the Run folder's drawing lock (`stages.drawing`): a kernel lock (`flock`) on `.drawing.lock` there, the errand folder's for `<A>/<E>/across`, once, around the plot and stats stages, never inside `plot.draw` (V314); the report stage builds after it is let go. A second drawing of the Run is refused at once, naming the holder by its `[N]` (`heimdall runs -w N follows it`) or its pid. The file holds one JSON line naming the last holder; the lock ends with its process. `--plan` and `heimdall u-res rank` take none.

**Drawing as jobs.** `plot.listed` and `measure.listed` compute in this process and give each a `plot.Stage`: its passes of jobs (`framework/painter/draw/graph.py`: a `py` job a page or view, a `cmd` job a typesetting, each naming what it `needs` and `writes`), its `then` (sheets, the sets' index).

`plot.run_stages` runs every stage's passes in one pool (`draw/pool.py`), at most `min(jobs, usable cores, [plot] workers)` at once, a worker replaced after `[plot] max_tasks_per_child` jobs; then each stage's finish and `then`. A job that raises fails alone and the jobs needing it are skipped; a worker that dies is made again and its jobs rerun one at a time.

A stop (the run's, or Ctrl-C) starts nothing more, gives running jobs `[plot] stop_grace` seconds, removes their `.part` files, and skips the `then`.

**The steps.** `say` is a `progress.Reporter` ([events](events.md)): a run shows `measuring`, then `drawing` (the one pool's `draw` row), then `reporting`; the end line `plot (mpl): N of M page(s) drawn in K page set(s)`. A run's plot stage (`draw_run`) gives the run's bus, so `heimdall runs -w` and the run log see it; `heimdall plot` in its own process prints every line.

**Ending in a report.** The `report` stage of a job (`[errand] stages` holding it, or `--stages …,report`) ends a whole drawing in the Run's report (`stages.report_after`), as the `reporting` section after `plotting` and `measuring` close, outside the lock. A drawing that failed a page or was narrowed (`--sets`, `--points`) makes none, said `report: skipped, …`; so does `--plan`. A failed report exits 1; the pages stay (V315).

## Measuring, or not

**A drawing without the stats stage** (`heimdall plot`, or `stages` without `stats`) measures nothing: `statistics/` is left byte for byte, and one line a set says how old its numbers are (V313). A page still shows its set's numbers as last measured. With `presets = false` and no `[stats]` nothing is measured (`measure.measures_nothing`).

**Stamps.** A stat set's numbers are kept while their stamp (`statstable.set_stamp`: its spec, lens, each row's measurement key, `[stats]` but its drawing keys, `[ranking]`, the numbers' code) is unchanged; each drawing job keeps its own stamp in its set's `stamps.json` (`draw/stamps.py`: its look slice, formats, the files it writes), so a look change draws only the jobs reading it. `--restat` measures every set again, `--redraw` draws every job again; both are refused with no stats stage. A summary pdflatex failed on leaves its set unstamped.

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
   - The engine's curves for every page, in-process (`_computed`: [engine](engine.md)); a page it refuses is said failed and drawn by none. Its numbers come from its stat set (`_with_statistics`, below).
   - `plots/<set>/` is cleared first but for an older drawing's `root/`, `mpl/` and `yoda/` (`sweep_sets.OLDER_DRAWINGS`; `_clear`, only under `results/`).
   - matplotlib draws the pages, a job each ([drawing](plot-backends.md)). A stop names the sets whose folders were cleared and not finished (`Reporter.cleared`, V352).
   - An `index.html` per set (`write_index`), and `plots/index.html` (`write_sets_index`).
   - Sheets tile what was drawn (`figures/layout.py`). A compare figure is drawn once a job, once all its configurations have complete points: in a sweep run in one process from its last document; in a queued sweep (a worker a configuration) by the last member of the sweep that the figure names (`plot.draw_compares`' `sweep`).
   - A failed page is counted, the run exits 1, the others are drawn. A page mpl failed on leaves its traceback's digest in the record's `logs/plot/` (`plot_data.failure_log`; the folder is a ContextVar, as a sweep's runs draw on threads). `heimdall u-rec clean` keeps it.

## Batches and numbers

**Batches** (`plot_pages._batches`): members by their `plot_points` tags, or by `[plot].sets` (`_set_cells`, `sweep_sets.set_entries`, `sweep_sets.chosen_points`, checked at plan time by `check_figures`), each cut by `split`; a batch is a page's `{batch}`. A selector `<point>/<shard>` chooses among a merged point's shards. merged, scan and compare figures pass `grouped=False`.

**Numbers:** a page measures nothing. `_with_statistics` reads, from the stat set its plot set reads (`statstable.numbers_for`: its `stats` key, else its own name, else `all`), what the page asks: `legend.metric`'s number a curve (a metric, its loss or its board place), `legend.flag`'s ♦ for a point the ensemble flags, `curves.order = "rank"` and `curves.highlight`. A point the set lacks shows "–", said once. A `view` figure draws a stat set's view ([plots-figures](../guide/plots-figures.md)).

## The style

A stack of TOML layers over `framework/schemas/style/base.toml`, checked against it at plan time (`check_style`, with `BOUNDS` for values no drawing can use). A key the drawer cannot honour is an error, never silently dropped: v1's `LegendXPos` was parsed and ignored ([plots-style](../guide/plots-style.md)).
