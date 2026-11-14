# Phase 3 · `where`, a list of `pages`, and `--plan`

Verified when: one set pages by `beam1` and then by `beam2`, `where` keeps its points and neither pages nor names, and `--plan` lists the derived cells with their sources.

### Step 3.1 · `where` (S)
- **Acceptance:** R7. `where = { pdf = "X" }` keeps only X's points, makes no page per pdf, puts nothing in a cell's name; a quantity in `where` and `pages` is refused.
- **Files:** `framework/runner/sweep.py` (`SET_KEYS` `:171`, `SetSpec` `:266`, `set_entries` `:294`, `set_cells` `:663`, `check_set` `:796`), `framework/schema/run.toml` (the set's keys, if the schema lists them); `docs/live/derived-axes.md`; `tests/runner/test_sweeps.py`.
- **Test seam:** `sweep.set_cells` and `check_set` with members of the real type.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_sweeps.py -k where`
- **Blocked by:** 2.1 (both edit `set_cells`).

### Step 3.2 · A list of `pages` (S)
- **Acceptance:** R8. `pages = [{ beam1 = "all" }, { beam2 = "all" }]` makes both groups of cells in order, none twice; with `curves` left out, a cell's curves are its points, labelled by R6.
- **Files:** `sweep.py` (`_pages_shape` `:443`, `set_cells`); `tests/runner/test_sweeps.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_sweeps.py -k pages_list`
- **Blocked by:** 3.1.

### Step 3.3 · `--plan`'s listing (XS)
- **Acceptance:** Functional §4: a set's line names its derived axes and their sources once; each cell's curves listed as today.
- **Files:** `framework/runner/plot.py` (`plan_lines` `:1767`); `tests/runner/test_plan.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plan.py -k derived`
- **Blocked by:** 3.2.

## Log
- **3.1 done.** `SET_KEYS` gains `where`; the filter is `SetSpec.held` (`_filter_shape`): R7 names it `SetSpec.where`, which already holds the set's place for its errors (Implementation_Notes). `set_cells` keeps the members matching it before `pages`; its quantities join `named` (no page by themselves; a derived axis in it counts, R3); `check_set` checks it as a filter; a set of `where` alone is a V163 set (`SetSpec.axes`). Refused in `set_entries`: a quantity in `where` and in `pages`, `curves` or `merge`. `[plot.sets]`' notes in `run.toml` name `where`; reference regenerated. Tests: `test_sweeps.py -k where` (2: kept, unnamed, unpaged, alone; the refusals and a tag no point has); with `test_docs.py`, `test_plot.py`: 829 passed, the two baseline failures. Old code: `a set takes no 'where'`.
