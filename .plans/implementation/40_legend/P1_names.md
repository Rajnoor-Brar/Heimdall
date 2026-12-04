# P1 · `legend.names`

Design: [R40](../../design_plans/20_stats/R40_legend.md) § The design; L1, N1, N2. Live doc: `docs/live/legend.md` (V537).

## Steps

**P1.1 The key** (XS). `[legend.names]` in `schema/run.toml`, after `[legend.metric]` (`:1169`): `page = true`, `type = "str|list|table"`, `default = "auto"`, doc and notes from R40 (auto, a list, `{ hide = [...] }`, `[]` blank; an errand page key, not a look). `sweep_sets.check_legend_names(value, quantities, where)`: `"auto"`, a list of strings, or a table whose only key is `hide` holding a list of strings; each string a quantity of the errand or a `[plot.derived]` axis, else refused `legend.names: '<name>' is no quantity of the run` with `did_you_mean` and the quantities; any other shape refused with the three forms as the hint. The schema checks the type; this checks the names, from `plot_checks.validate` (where a page's settings over `[plot]` are checked, with the errand's quantities at hand), for `[plot.legend]`, each set's keys and each figure's.
- Acceptance: the generated reference lists the key; a misspelt name and a wrong shape are refused at `check`, naming `legend.names`.
- Check: `python -m pytest -q tests/runner/test_legend_names.py -k refused`.
- Files: `framework/schema/run.toml`, `framework/runner/sweep_sets.py`, `framework/runner/plot_checks.py`, `tests/runner/test_legend_names.py` (new).
- Seam: `check_legend_names` alone, and `config.load` of an errand with each bad form (helpers' `raw`/`parse_at`).
- Blocked by: —. Log: 2026-12-04 done in `bb588d2`; a set's own place is `[plot].sets[N].legend.names` (set_entries' `where`), as every set key's.

**P1.2 Resolution** (S). `sweep_sets.legend_groups(labelled, names, quantities, members, values) -> (groups, blank)`, pure:
- `"auto"` → `(labelled, False)`.
- a list → for each name in order: the first group of `labelled` containing it (not yet taken); else, when the name is a derived axis whose `derived_from` is in a group of `labelled` and it takes more than one value among `members`, `[name]`; else nothing. `[]` → `([], True)`.
- `{hide}` → `labelled` less every group holding a hidden name or a derived axis of a hidden source.
- Acceptance: each form on a built `labelled`; order follows the list; a name not varying is left out; `[]` is blank.
- Check: `python -m pytest -q tests/runner/test_legend_names.py -k groups`.
- Files: `framework/runner/sweep_sets.py`, the test.
- Seam: the function, with `Quantity` objects (the real type, never tuples) and members from `four(scratch)`'s points (`tests/runner/test_sweeps.py:265`, imported or copied as a helper).
- Blocked by: P1.1. Log: 2026-12-04 done in `bb588d2`; two choices off the plan, in Implementation_Notes (blank when nothing is left; a one-curve page keeps what it names).

**P1.3 Applied to pages** (S). In `plot_pages._cells`' last loop (`plot_pages.py:481-485`), after `labelled` is settled: `names = chosen("legend.names", "auto", "auto", (override, layered(p.settings, page_keys(keys))))`; `labelled, blank = legend_groups(...)`. The tuple carries `blank`; `_object_pages` and `_overlay_pages` pass it to `_curve_label(..., blank=blank)`, which with `blank` returns only the curve's own label (`curve_label`, a merge's label), `""` when it has none, never the errand's name. `plot.py:345` and `:360` (`--plan`'s lines) are unchanged: they keep naming every group. `plot_pages.py` stays at most 800 lines (`test_sizes`): logic in `sweep_sets`, calls here.
- Acceptance: with nothing set, every page of the `stage` fixture byte for byte (document TOML); `names = ["lepton"]` on a set paging nothing over `lepton` × `pdf` gives entries "em"/"ep" only; `{hide = ["lepton"]}` the same; `[]` blank entries; a set's own `[plot.sets.<s>.legend] names` over `[plot.legend]`'s; the colours and lines unchanged in all.
- Check: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k names`.
- Files: `framework/runner/plot_pages.py`, `framework/runner/plot_checks.py` (`_curve_label`), `tests/integration/test_plot_stage.py`.
- Seam: `plot_pages.pages(replace(errand, plot=…), configuration, plans)` on the `stage` fixture, comparing `p.document["curve"][i]["label"]` and `["style"]`.
- Blocked by: P1.2. Log: 2026-12-04 done in `bb588d2`. The cell tuple carries `(named groups, blank)` beside the groups that tell curves apart: `_curve_look` keeps the latter, so a hidden quantity keeps its V67 style. Checked: `test_plot_stage.py -k names` 3 passed; with the plot stage file, test_sweeps, test_derived_axes, test_style_read, test_sizes, test_key_spelling: 282 passed.

**P1.4 Live doc** (XS). `docs/live/legend.md`: Now holds `legend.names`; Decisions V537 (names an errand page key, text only, applied in `_cells` to both paths; `[]` blank); `affects` gains `plots-sets`.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P1.3. Log: 2026-12-04 done in `bb588d2`; test_docs 674 passed.
