# 08 · Implementation method

One round, after 05 (the report's default sections are typeset in 05's renderer; doing 08 first would move code 05 then rewrites). One concern a commit, the test failing first. Live doc: `docs/live/presets.md`, affecting `errand-file`, `settings-errand`, `settings-report`, `reports`, `plots-statistics`.

### Step 1.1 · `heimdall:` names resolve (S) · closed 08 1.1
- **Acceptance:** `[file] import = ["heimdall:default"]` reads `framework/presets/default.toml` (an empty file at this step); an unknown preset is refused, listing those there; `[report] template = "heimdall:default"` resolves.
- **Files:** `framework/runner/config.py` (`_import_path`, `_assignment_of`, `_rebased`); `framework/presets/default.toml` (empty).
- **Test seam:** `tests/runner/test_imports.py`.
- **Check:** `pytest tests/runner/test_imports.py -q -k heimdall`
- **Blocked by:** none.

### Step 1.2 · `[file] presets`, imported first (S) · closed 08 1.2
- **Acceptance:** absent means `["heimdall:default"]`; `false` means none; a list names others; a preset holding `[errand]` is refused; `--show-config` names the preset as a source.
- **Files:** `config.py` (`_imports`, `:840`); `framework/schema/run.toml` (`[file.presets]`).
- **Test seam:** `tests/runner/test_imports.py`, `test_config.py`.
- **Check:** `pytest tests/runner/test_imports.py tests/runner/test_config.py -q -k presets`
- **Blocked by:** 1.1.

### Step 2.1 · The preset's lists; the registry flag removed (S–M) · closed 08 2.1
- **Acceptance:** the preset holds today's defaults; `Metric.default` and `default_metrics()` are gone; every fixture test passes unedited, which is the byte-for-byte check.
- **Files:** `framework/presets/default.toml`; `framework/stats/metrics.py`; `framework/runner/statstable.py` (`:70-76`); `framework/stats/ranking.py` (`settings_of`).
- **Test seam:** `tests/runner/test_stats_registry.py` (the preset's names are registry metrics); the whole fast suite (no output changes).
- **Check:** `pytest -q` (fast suite)
- **Blocked by:** 1.2.

### Step 2.2 · The report's sections in the preset; `set = "*"` and the first set measured (M) · closed 08 2.2
- **Acceptance:** the preset's three sections give, for every fixture, the recipe `default_recipe` gives today (compared as data, then the reports byte for byte); `set = "*"` and a stats section with no `set` work in any recipe; `presets = false` with no sections is refused as [Functional](Functional.md) §1 says.
- **Files:** `framework/runner/report.py` (`default_recipe` at `:328`, and where it is chosen); `framework/schema/report.toml`.
- **Test seam:** `tests/runner/test_report.py`.
- **Check:** `pytest tests/runner/test_report.py tests/runner/test_report_build.py -q`
- **Blocked by:** 2.1.

### Step 2.3 · `presets = false` measures nothing (S) · closed 08 2.3
- **Acceptance:** a fixture config with `presets = false` and no `[stats]` draws, writes no `statistics.csv`, and leaves an existing `statistics/` byte for byte.
- **Files:** none expected (C1, and the empty metric list); `runner/plot.py` if a set with no metrics still clears.
- **Test seam:** `tests/integration/test_plot_stage.py`.
- **Check:** `pytest tests/integration/test_plot_stage.py -q -k presets`
- **Blocked by:** 2.1.

### Step 3.1 · Plot documents name and read their presets (S) · closed 08 3.1
- **Acceptance:** a new document carries `[source] presets`; an older document (fixture `tests/reference/` is never touched; use a document written in `tmp_path` without the key) draws as before.
- **Files:** `framework/runner/plotdoc.py` (writer and `load`).
- **Test seam:** `tests/runner/test_plot.py`.
- **Check:** `pytest tests/runner/test_plot.py -q -k presets`
- **Blocked by:** 2.1.

### Step 4.1 · `[errand].name` optional (S) · closed 08 4.1
- **Acceptance:** each row of [Functional](Functional.md) §2.
- **Files:** `framework/schema/run.toml` (`:99-101`); `config.py` (the errand's build); every errand-level reader found by grep.
- **Test seam:** `tests/runner/test_config.py`, `test_across.py`, `test_status.py`.
- **Check:** `pytest tests/runner/test_config.py tests/runner/test_across.py tests/runner/test_status.py -q -k name`
- **Blocked by:** none.
