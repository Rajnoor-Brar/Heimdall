# Phase 2 · The preset's contents

Verified when: `Metric.default` is gone, every fixture's output is as before, the default report's sections come from the preset, and `presets = false` with no `[stats]` measures nothing.

### Step 2.1 · The lists; the registry flag removed (S–M)
- **Acceptance:** R3. The preset's `[stats] metrics` equals today's `default_metrics()` and `[ranking] metrics` today's default weights' keys, in registry order (a test computes both from the code at the step's start and holds the file to them, then the flag goes). Every reader of Found while planning reads `defaults()`. The sidecar's `default` key is unchanged for every metric. The fast suite passes unedited.
- **Files:** `framework/presets/default.toml`, `framework/stats/presets.py` (new), `framework/stats/metrics.py`, `stats/table.py`, `stats/ranking.py`, `framework/plot/figures/bars.py`, `framework/runner/statstable.py`, `runner/house.py`; `tests/runner/test_stats_registry.py`, `test_imports.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** 1.2.

### Step 2.2 · The report's sections in the preset (M)
- **Acceptance:** R5–R7. The preset's three sections give, for each fixture's sources, the same recipe as `default_recipe` at the step's start (compared as data), then the same reports' `.tex`; `set = "*"` and a `stats` section with no `set` work in any recipe; `presets = false` with no sections is refused; `make_report` skips with its line.
- **Files:** `framework/presets/default.toml`, `framework/runner/report.py` (`:302-337`, the recipe reader), `framework/runner/cli.py` (`report_after`'s line), `framework/schema/report.toml` (`set = "*"`'s note); `tests/runner/test_report.py`, `test_report_build.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_report.py tests/runner/test_report_build.py tests/runner/test_plot.py`
- **Blocked by:** 2.1.

### Step 2.3 · `presets = false` measures nothing (S)
- **Acceptance:** a fixture config written in scratch with `presets = false` and no `[stats]` draws, writes no `statistics.csv`, and leaves an existing `statistics/` byte for byte. If a set with no metrics still clears its folder, `plot.py` is fixed here.
- **Files:** none expected; `framework/runner/plot.py` if it clears; `tests/integration/test_plot_stage.py`.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k presets`
- **Blocked by:** 2.1.

## Log
