# P4 · Every reader-facing quantity on its label

Design: [R40](../../design_plans/20_stats/R40_legend.md) § Quantity labels; L7, L8. Live doc: `docs/live/quantity-labels.md` (V541).

## Steps

**P4.1 Plot pages** (S). `plot_pages.fixed_lines` (`:616`): `f"{quantity_label(quantity)} = {value_label(...)}"`. The scan figure's x title (`:99`): `quantity_label(errand.quantities[figure.x], axis=True)`. P3.1's key titles already use it.
- Acceptance: with no label, the fixed lines and the scan title as before; with `label = '$\ell$'` on `lepton`, `$\ell$ = em`.
- Check: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k "fixed or scan"`.
- Files: `framework/runner/plot_pages.py`, `tests/integration/test_plot_stage.py`.
- Blocked by: P2.2. Log: 2026-12-04 done in `790232b`; `test_plot_stage.py -k "fixed or scan"` 5 passed.

**P4.2 Derived axes** (S). `derived.KEYS` gains `axis_label`; the schema's `[plot.derived]` notes say it. `Quantity(…, label=entry.get("axis_label") or f"{quantity_label(source)} (part {part})")` (`derived.py:81`); the default part label (`:75`) becomes `f"{that label} = {p}"`.
- Acceptance: `axis_label` used; without it, the source's label with the part; the default part label from it; a derived axis's tags unchanged.
- Check: `python -m pytest -q tests/runner/test_derived_axes.py`.
- Files: `framework/runner/derived.py`, `framework/schema/run.toml`, `tests/runner/test_derived_axes.py`.
- Blocked by: P2.2. Log: 2026-12-04 done in `790232b`; the part is `part`'s own number, from 0 (`$E$ (part 0)` for `part = 0`). test_derived_axes 12 passed.

**P4.3 Today's stats drawings and documents** (S). `landscape.py:73` axis titles `quantity_label(axis.quantity …, axis=True)` and `:138` the title, from labels the landscape's input carries (`stats/landscape.py`'s `Axis` gains `label`, set by `axis_of(quantity, values, numbers, label=…)` from a `{quantity: label}` its `landscapes(…)` caller passes, built with `values.quantity_label(…, axis=True)`); `:194` the CSV's cell keeps the slugs. `summary_model.py:437` groups `f"{label} = {value}"`. `report_sources.py:151` `f"{label} = {t}"`. Where a site has only a name and no `Quantity`, its caller passes the label in; no site reads the vocabulary but `values.quantity_label`.
- Acceptance: with no label, the landscape's PNG and CSV, the summary's TeX and HTML, and the report's text as before; with a label, it shows at each site and every file name and CSV cell is unchanged.
- Check: `python -m pytest -q tests/runner/test_landscape.py tests/runner/test_summary_layout.py tests/runner/test_quantity_labels.py -k sites`.
- Files: `framework/plot/figures/landscape.py`, `framework/stats/landscape.py`, `framework/plot/figures/summary_model.py`, `framework/runner/report_sources.py`, the tests.
- Seam: each module's own test file; a `sites` test in `test_quantity_labels.py` driving the landscape and summary from a built table.
- Blocked by: P2.2. Log: 2026-12-04 done in `790232b`. As built: `stats.landscape.Axis.label` (and `.shown`), `landscapes(…, labels=)`; the labels come from `statstable.quantity_labels(numbers, axis)`, reading the Run's plot document; `bars.draw`, `summary_of`, `summary_model` take `labels`; the summary's Best by value titles and groups by label, keys by name; `report_sources` facts by label (tested in test_report). Left: the summary web page's landscape captions, and `report_place`'s summary (no document there): Postponed.

**P4.4 Live doc** (XS). `docs/live/quantity-labels.md`: the sites; Decisions V541 (`axis_label`, the default from the source).
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P4.3. Log: 2026-12-04 done in `790232b`. The wide run (test_plot_stage and 14 runner files): 1361 passed, 2 failed, neither the round's (Implementation_Issues).
