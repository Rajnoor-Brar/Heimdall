# Implementation notes

Each decision made off the plan: its date, step, why and where.
- **2026-11-15 · 1.1 · The import tests are in `tests/runner/test_layers.py`;** the plan's `test_config.py` does not exist. The presets tests patch `config.presets_root` to a scratch folder, so no test writes `framework/presets/`.
- **2026-11-15 · 1.2 · Presets are read for the file being run alone** (R2 says "in `_imports`", which recurses): an imported file's own presets would add a second preset layer (Never: a layer beyond the one preset) and would let a shared file undo `presets = false`. Live doc V380.
- **2026-11-15 · 1.2 · `--show-config`'s preset lines are at the level of a table's keys** (`stats.metrics`, `report.section`): `[plot]` merges deeper, but the preset gives no `[plot]` key yet.
