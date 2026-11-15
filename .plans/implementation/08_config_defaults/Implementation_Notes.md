# Implementation notes

Each decision made off the plan: its date, step, why and where.
- **2026-11-15 · 1.1 · The import tests are in `tests/runner/test_layers.py`;** the plan's `test_config.py` does not exist. The presets tests patch `config.presets_root` to a scratch folder, so no test writes `framework/presets/`.
- **2026-11-15 · 1.2 · Presets are read for the file being run alone** (R2 says "in `_imports`", which recurses): an imported file's own presets would add a second preset layer (Never: a layer beyond the one preset) and would let a shared file undo `presets = false`. Live doc V380.
- **2026-11-15 · 1.2 · `--show-config`'s preset lines are at the level of a table's keys** (`stats.metrics`, `report.section`): `[plot]` merges deeper, but the preset gives no `[plot]` key yet.
- **2026-11-15 · 2.1 · A plot document leaves out what a preset gave,** now, not at 3.1: once the preset held the lists, every new document would have copied them, changing `plot.toml` and what `--style-sync` compares (Assumption 2). 3.1 adds `[source] presets` and the reading; until then a document without the lists falls back to the preset's lists through `default_metrics()` and `settings_of`, as before.
- **2026-11-15 · 2.1 · `table.default_metrics()` stays** as the preset's `[stats] metrics` (Design said it goes with the flag): its four callers keep one name, and the fact has one owner, the file.
