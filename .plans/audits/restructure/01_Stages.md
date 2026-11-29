# 01 · Stages: run, plot, stats, report

Source: `Prompt.md`, "complicated convolutions of different parts that should just be independent but coordinated (run plot stats report)". Stage 1. Read from the code at `fc70439`.

## What holds today

- **`run_one` is the whole chain in one function** (`cli.py:1886-2088`, 200 lines): pre, points, combine, post, plot, the across document, the verdict and the bus's teardown, each stage hand-written with its own `halted(...)` and its own verdict string. The stage list is `STAGES`, but its order is the code's order, not the list's.
- **The plot stage measures.** `plot._draw_stage` (`plot.py:1882-1943`) draws, then either measures in the same Paint pass (`table=bool(stats) and not separate`), or calls `measure`, or draws the metric figures, by three branches on what `stats` and `[stats]` hold. Statistics code (`_tables`, `measure`, `_measure`, `_metric_figures`, `plot.py:2108-2278`) lives in `plot.py`.
- **The plot stage also draws other things:** sheets and compare figures, inside each configuration's drawing (`plot.py:1911-1942`). A compare figure is drawn once per configuration it names (I-46).
- **`heimdall plot` is three commands:** draw (`plot_here`), measure (`--stats-only` → `cmd_stats`), restyle (`--style-sync` → `style_sync`, which draws again with `--replot`). Each has its own target rules (file 02, finding 2.2), and six refusals between their flags (`cli.py:2198-2219`).
- **The report draws.** A report's figure that Paint fails on is drawn by mpl from inside `report.py` (`_draw_for`, `report.py:2294`), through `plot.draw(..., fallback=...)`.

## Findings

### 1.1 The stages call each other instead of being called in turn · high · confirmed by reading
A stage is not a unit with an input and an output: `plot` decides whether it measures, `run_one` decides whether it draws, and `report` may draw. So "measure again" or "report without drawing" each needed a flag on another stage (`--stats-only`, `--no-stats`, `--restat`, `--no-plot`, `--only plot`, `--stages`). **Overlaps** I-35 (a session module), I-46 (compare figures), I-70 (one stage selector).
**Proposed:** four stage functions with one signature, each reading a Run folder and writing its own part of it:

| Stage | Reads | Writes | Asks for |
|---|---|---|---|
| `points` | the plan | `records/…`, `points/` | nothing |
| `plot` | the Run's `plot.toml`, its points | `plots/<set>/` | nothing (it never measures) |
| `stats` | the same pages' numbers | `statistics/<set>/` | nothing |
| `report` | `plots/`, `statistics/` | `reports/…` | `plot` or `stats` when what it needs is missing or stale, said |

`run` walks a list of them; each command (`run`, `plot`, `stats`, `report`) is the same function with its own default list. A stage's "after me" is data (`then = ["stats"]`), not a call.
**Check:** `grep -n "measure\|_tables" runner/plot.py` finds nothing; `heimdall plot RUN` writes nothing under `statistics/`; one test runs each stage alone on the fixture Run.

### 1.2 Measuring and drawing share one Paint pass, by design · medium · confirmed by reading
`_draw(..., table=True)` reads the pages' numbers while drawing them, so splitting 1.1 costs a second Paint pass (`--ranges-only`). I-168 measured Paint at 1.7–2.9 s of a 334–368 s pass, so the second pass costs under 1 % of a statistics pass. **Check:** the same profile after the split.

### 1.3 `run_one` hand-codes each stage's stop, verdict and teardown · medium · confirmed by reading
Five copies of "if halted(stage): return 6", four verdict spellings, and a `finally` of eight unsubscribes (`cli.py:2061-2088`). A stage table with `run(stage) -> Outcome` removes the copies. **Overlaps** I-35. **Check:** `run_one` under 60 lines, `tests/runner/test_execute*.py` and the stop/pause tests unchanged.

### 1.4 Which stage runs is decided by ten switches in three places · high · confirmed by reading
In the file: `[errand] plot`, `[errand] stats` (and each configuration's), `[plot] statistics` (`schema/run.toml:998`), `[plot] make_report` (`:1024`, "a drawing … ends in its report … inside the same drawing"), and `presets = false` with no `[stats]` (`plot.measures_nothing`). On the command line: `run --no-plot`, `--no-stats`, `--only plot`, `--stages`; `plot --stats-only`, `--no-stats`, `--restat`. Their interactions are prose (`make_report`'s note lists seven cases where it does not report). With 1.1's stages the file says one list, `[errand] stages = ["points", "plot", "stats", "report"]`, and the command line `--stages`; every other switch goes. **Overlaps** I-70, and the previous audit's Q1.1 answer (a drawing with no stats options measures nothing), which this keeps. **Check:** `grep -n '"make_report"\|"statistics"' runner/*.py` finds no gate; the schema has one stage key.

### 1.5 Compare figures and sheets are drawn inside each configuration's drawing · medium · confirmed by reading
Already I-46; listed so the stage design homes it: a compare figure is a stage of the errand (after every configuration's `plot`), and a sheet is a step of `plot` after its pages.
