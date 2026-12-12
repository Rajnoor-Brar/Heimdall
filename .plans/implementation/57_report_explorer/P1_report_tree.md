# P1 · The report as a document preset (E-6, first half)

Design: [R43](../../design_plans/20_stats/R43_documents.md) § The report on the engine; § A section preset (include). D1, D3.

**P1.1 The report's blocks** (M).
- `documents/blocks/pages.py`, `compare.py`, `tools.py`: each `fill(block, section, inputs)` returns its data from the report's inputs (round 43's P5.1 contract: data, no jobs). The data are today's `report_plan` grids (`_pages_section` `:487`, `_compare_section` `:567`) and tools table (V210); `files` (round 43's) takes the report's `_files_section` (`:590`).
- `documents/model.py`'s `pages`, `compare`, `tools` lose round 43's refusal in a report preset; a summary preset still refuses them.
- **The runner's side** stays in `runner/`: `report_plan.py` keeps sources, drawings and what a section asks (`configured`, `_drawing`, `Drawing.want`, `set_head`, `batch_label`) and builds `blocks.Inputs` for the report, as `summary_engine.py` does for the summary.
- Acceptance: each block's data equal today's grid or table for the fixture sources.
- Check: `pytest -q tests/runner/test_documents_blocks.py tests/runner/test_report_build.py`.
- Blocked by: P0.

**P1.2 The report preset and `include`** (M; D3).
- `documents/presets/report.toml` and its sections (`sections/report-*.toml`): D3's order. A Results section is `include = "summary.overview"` and `include = "summary.marginals"` for each measured set (`set = "*"`, as `Pages: {set}` today).
- A recipe's `[[report.section]]` reads as today (`title`, `note`, `from`, `pages`, `set`, `batches`, `layout`, `columns`, `label`, `optional`, `compare`, `stats`, `bars`, `files`, `tools`, `hide`, `plot`), each mapped onto a section of the tree; `stats = [...]` into `view` and `table` blocks (Not yet specified, planned).
- `report_sources.HEADLINE` goes; `presets/default.toml`'s report sections become the preset's (the default preset file keeps `[stats]` and the rest).
- `--plan` on `heimdall u-res report` prints the tree.
- Acceptance: the default report's tree is D3's; a recipe's sections land where today's would; an unknown section key is refused naming the known.
- Check: `pytest -q tests/runner/test_documents_build.py tests/runner/test_report.py tests/runner/test_report_build.py`.
- Blocked by: P1.1.
