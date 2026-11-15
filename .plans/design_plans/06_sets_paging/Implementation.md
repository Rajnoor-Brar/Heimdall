# 06 · Implementation method

One round, after G3 and G11. One concern a commit, the test failing first. Live doc: `docs/live/derived-axes.md`, affecting `plots-sets`, `settings-plot`.

### Step 1.1 · The schema and the loader (S)
- **Acceptance:** a document with `[plot.derived.beam1]` loads with a `beam1` quantity whose values are the parts, and each member's index. Each refusal of [Functional](Functional.md) §1 is raised, naming the point.
- **Files:** `framework/schema/run.toml`; `framework/runner/plotdoc.py` (`load`, the `Quantity` construction at `:293`); the `Quantity` class (it is in `runner/quantities.py` or `plotdoc.py`: the implementer finds it) for `derived_from`.
- **Test seam:** `tests/runner/test_plot.py` or a new `test_derived_axes.py`, with a small plot document written in `tmp_path` holding a list-valued quantity.
- **Check:** `pytest tests/runner/test_derived_axes.py -q`
- **Blocked by:** G3, G11.

### Step 1.2 · Refused in `[ranking].by` (XS)
- **Acceptance:** `[ranking] by = ["beam1"]` is refused, naming `energies`.
- **Files:** `framework/stats/ranking.py` (where `by` is resolved).
- **Check:** `pytest tests/runner/test_ranking_settings.py -q -k derived`
- **Blocked by:** 1.1.

### Step 2.1 · Pages and curves by a derived axis; the label rule (S)
- **Acceptance:** a set with `pages = { beam1 = "all" }` draws a page per E_e. Its curves are labelled by E_p. The pages equal those of the explicit sets, file for file, except for their folder.
- **Files:** `framework/runner/plot.py` (`label_of`).
- **Test seam:** `tests/integration/test_plot_stage.py`: draw both forms in scratch and compare the pages' `.toml` documents (Paint's input) after removing the folder name; then the PNGs' sha256.
- **Check:** `pytest tests/integration/test_plot_stage.py -q -k derived`
- **Blocked by:** 1.1.

### Step 3.1 · `where` (S)
- **Acceptance:** `where = { pdf = "X" }` keeps only X's points, makes no page per pdf, and puts nothing in the cell's name. A quantity in `where` and `pages` is refused.
- **Files:** `framework/runner/sweep.py` (`SET_KEYS` at `:171`, `SetSpec` at `:266`, `set_entries`, `set_cells` at `:663`, `check_set` at `:796`).
- **Test seam:** `tests/runner/test_sweeps.py` (the set code, with fake members of the real member type).
- **Check:** `pytest tests/runner/test_sweeps.py -q -k where`
- **Blocked by:** none.

### Step 3.2 · A list of `pages` (S)
- **Acceptance:** `pages = [{ beam1 = "all" }, { beam2 = "all" }]` makes both groups of cells in order, none twice.
- **Files:** `sweep.py` (`_pages_shape` at `:443`, `set_cells`).
- **Test seam:** `tests/runner/test_sweeps.py`.
- **Check:** `pytest tests/runner/test_sweeps.py -q -k pages_list`
- **Blocked by:** 3.1.

### Step 3.3 · `--plan`'s listing (XS)
- **Acceptance:** `--plan` prints the derived axes' sources once a set, as in [Functional](Functional.md) §4.
- **Files:** `runner/plot.py` or `cli.py` (wherever `--plan` lists cells).
- **Check:** `pytest tests/runner/test_plan.py -q -k derived`
- **Blocked by:** 2.1, 3.2.

### Step 4.1 · Short figures inline (XS)
- **Acceptance:** inline figures stay inline in the written document; a long one gets its block; a read-write-read round trip is unchanged.
- **Files:** `framework/runner/plotdoc.py` (the writer, beside `HEADERS` at `:168`).
- **Test seam:** `tests/runner/test_plot.py` (the writer).
- **Check:** `pytest tests/runner/test_plot.py -q -k inline`
- **Blocked by:** none.

## After the round (reported, not a gate)

On a copy in scratch of a real study's plot file, write the one derived set in place of its six, run `heimdall plot --plan` against a copied Run, and report the cells. Nothing is written into the work dir: the developer edits their own file.
