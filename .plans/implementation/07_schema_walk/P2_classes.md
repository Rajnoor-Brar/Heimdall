# P2: the figure classes as data

Verified when `framework/schema/figure_classes.toml` holds every class's rules and its plan line, `config.check_plot` and `plot.py` read it, and `check_plot` has no `kind ==`.

## P2.1 `figure_classes.toml` · S
- **Acceptance:** `framework/schema/figure_classes.toml`, one table per class. Its fields:

  | Field | Meaning |
  |---|---|
  | `needs` | keys it must have |
  | `own` | keys only it takes: any other class refuses them |
  | `refuses` | keys it refuses beyond the others' `own` |
  | `only` | if set, the only keys it takes |
  | `labels` | `"objects"` (one per object), `"configurations"` (one per configuration) or `"none"` (it takes no labels) |
  | `pages_by` | `"sets"` or `"plot_points"`. With `plot_points`, `sets` and `split` are refused |
  | `objects` | `{ count = N }`, `{ max = N }`, `{ count = N, by = "<key>", when = { "<prefix>" = M } }` (another key's value changes the count), or `{ optional_when = { "<key>" = [values] } }` |
  | `plan` | the `--plan` line, today's `FIGURE_PLANS` entry with its `{name}`, `{over}`, `{x}`, `{y}`, `{metric}` and `{configurations}` |
  | `texts` | the class's own words in its messages: `why` (after "takes no X:"), `hint`, and one per needed key |

  From `check_plot` at `fc70439`, the rows are:
  - **`defined`:** needs `objects`; refuses `labels`, `name`; labels `none`; pages by `sets`;
  - **`overlay`:** needs `objects`; labels `objects`; pages by `sets`;
  - **`derived`:** needs `objects`, `op`; own `op`; labels `none`; objects `{ count = 2, by = "op", when = { "projection" = 1 } }`;
  - **`merged`:** needs `objects`, `over`; own `over`; labels `none`; pages by `plot_points`;
  - **`scan`:** needs `x`, `y`; own `x`, `y`; labels `none`; pages by `plot_points`; objects `{ max = 1, optional_when = { y = ["sigma", "entries"] } }`. `y`'s pattern `sigma|entries|integral|mean|bin:[1-9][0-9]*` goes into `run.toml`'s figure `y` entry as a `pattern` field, which `schema.check_value` learns to test;
  - **`compare`:** needs `objects`; own `configurations`; labels `configurations`; pages by `plot_points`;
  - **`sheet`:** needs `pages`; own `pages`, `columns`; only `class`, `name`, `pages`, `columns`;
  - **`metric`:** needs `objects`, `metric`; own `metric`, `sort`; refuses `labels`, `over`, `op`, `x`, `y`, `configurations`, `band`, `ratio`, `normalise`.

  Every class's `texts` carries the words its message has today, so the pinned phrases are produced unchanged.
- **The loader:** `schema.figure_classes() -> dict[str, FigureClass]` (`@functools.cache`), a frozen dataclass per class. An unknown field in the TOML is refused at load, as `schema.spec()` is.
- **Files:** new `framework/schema/figure_classes.toml`, `framework/runner/schema.py`, `framework/schema/run.toml` (the `y` pattern, and the figure `class` key's `choices`, read from the classes' names by the reference generator), new `tests/runner/test_figure_classes.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_figure_classes.py tests/runner/test_docs.py`.
- **Seam:** the loader over the shipped file gives eight classes. A scratch TOML with a field `needz` is refused.
- **Blocked by:** P1.3.
- **Log:** done (51a0211). `framework/schema/figure_classes.toml`, eight classes, with the fields of its header: plan, pages_by, labels, labels_text, only, own, refuses, needs, values, objects. Deviations: `own`, `refuses`, `needs` and `values` are lists of rules, each with its own text, place and hint, rather than one `texts` table (a class's messages differ by rule, not by key); scan's `y` pattern is a `values` rule of the class, not a `pattern` field of run.toml's [figure.y], so its refusal keeps the scan's words (a schema pattern would refuse first, in the walk, with the generic words). The class key's choices are the file's tables (`choices = ["figure_classes"]`, replaced in `schema.spec` as `registry` is). `schema.figure_classes()` refuses an unknown field. Seam: test_figure_classes (eight classes; `needz` refused).

## P2.2 `check_figure` reads the classes · M
- **Acceptance:**
  - `config.check_plot`'s figure loop becomes `config.check_figure(table, at)`. It reads `schema.figure_classes()[table.get("class", "defined")]` and applies, in this order:
    1. `only`;
    2. every other class's `own` the figure has;
    3. `refuses`;
    4. `pages_by`;
    5. `needs`;
    6. `objects`;
    7. `labels`;
  - each rule raises through one template per rule kind. The fixed words are in the template (`"a {cls} figure takes no {key}"`, `"{key} is a {owner} figure's"`, `"a {cls} figure needs {key}"`) and the class's words come from `texts`;
  - the `sets` entries' check (`set_entries`) runs for a class paging by `sets`;
  - `grep -n "kind ==\|kind in\|kind !=" framework/runner/config.py` finds nothing in `check_plot` or `check_figure`.
- **Files:** `framework/runner/config.py`, `framework/schema/figure_classes.toml`.
- **Check:** that grep; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_figure_classes.py tests/runner/test_set_merge.py`, with their asserted phrases unchanged; then the fast suite, and the slow `tests/integration/test_plot_stage.py` alone.
- **Seam:** `test_figure_classes.py` gains, for each class, one figure per rule that breaks it. Each is refused with the same text `check_plot` gave at `fc70439`. The texts are written into the test from a run at the round's starting commit, and that run is in the log.
- **Blocked by:** P2.1.
- **Log:** done (51a0211). `config.check_figure` applies only, the others' own, refuses, pages_by, needs, values, objects, labels; three fixed templates (paging by plot_points, a figure needs objects, a label per object). No `kind` branch is left in config. The texts: 34 refusals recorded from the code at 3622b25 (`forge`-less: the scratchpad's fig_cases.py), compared after: identical but the article, which the code had as "a overlay" (5 messages) and is now "an overlay" (`FigureClass.article`); one pinned phrase in test_plot changed with it. Ten valid figures pass. Fast suite 2981 passed with P3.

## P2.3 `--plan` reads the classes · XS
- **Acceptance:** `plot.FIGURE_PLANS` is deleted, and `plot._plan_outputs` formats each figure's class `plan`.
- **Files:** `framework/runner/plot.py`, `tests/runner/test_plot.py`.
- **Check:** `grep -n "FIGURE_PLANS" framework/runner/*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py`.
- **Seam:** `plot --plan` on a scratch Run with a scan figure prints the same line as before.
- **Blocked by:** P2.2.
- **Log:** done (51a0211). `FIGURE_PLANS` deleted; `_plan_outputs` formats the class's `plan`. Seam: test_plan_says_what_each_figure_makes_by_its_class (a scan and a merged figure's lines, as before).
