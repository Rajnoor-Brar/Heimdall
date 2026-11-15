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
- **2026-11-15 · 2.1 done.** `framework/presets/default.toml` holds `[stats] metrics` (today's `default_metrics()`: the eleven `default=True`, `n_eff` shown, the gates among them; 12) and `[ranking] metrics` (the eleven), in registry order, read from the code at `0ac4fe4`. `framework/stats/presets.py`: `defaults()` (cached), `stats_metrics()`, `ranking_metrics()`. `Metric.default` and its eleven `default=True` are gone. Readers: `table.default_metrics()` (kept, now the preset's list; used by `columns_for`, `statistics_of`, `write_statistics`, `statstable.metric_names`), the sidecar's `"default": n in presets.ranking_metrics()`, `ranking.settings_of`'s default weights, `ranking.TOLD`, `bars.default_names`, `house._ranking_lines` (two lines). Found here: with the preset non-empty, its keys reached every Run's plot document through the config's merged tables, changing `plot.toml` (and so `--style-sync`'s comparison, `test_style_sync_takes_the_configs_ranking`). `plotdoc.unpreset`/`ranking_chosen` leave a preset's keys out of what a document is written with and what a sync compares, which keeps every document as it was; every draw reads its document (`plot.draw(doc, …)`, `cli.py:736, 2461, 2569`, `report.py:2272`), so the stamps are as before. Golden strings changed: `test_layers.py`'s two `included == {…}` now hold the preset's two keys (`PRESET_GAVE`); the registry, ranking and metrics tests that read `m.default` read `presets.ranking_metrics()`. New: `test_the_default_preset_holds_the_defaults_in_registry_order_and_the_registry_no_flag`; on `0ac4fe4`: `ImportError: cannot import name 'presets' from 'stats'`. Check: fast suite `tests/runner -m 'not slow'` **2558 passed, 2 failed (the baseline two), 11 skipped**. Live doc: what the preset holds, the document, V381.
