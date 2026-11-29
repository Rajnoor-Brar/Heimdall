# P1: one walk of the schema

Verified when every table of an errand file and of a plot document is checked because it is there, and an unknown key at any depth is refused, naming its place and where it belongs.

## P1.1 The tree, the walk, the errand file · M
- **Acceptance:**
  - `framework/schema/run.toml` gains `[tree.errand]`: one entry per table path an errand file may hold, in round 06's names. At pickup the list is read off `config.parse`'s and its checkers' `schema.check` calls (`grep -n 'schema.check' framework/runner/*.py`), each written to the log as `path → table`. At `fc70439`, translated to v3's tables by round 06's name table, it is:

    ```toml
    [tree.errand]
    "file" = { table = "file" }
    "errand" = { table = "errand" }
    "cfgs.*" = { table = "cfg" }
    "tools.*" = { table = "tool", extra = true }        # a tool folder's [options] are checked by tools
    "quantities.*" = { table = "quantity" }
    "plot" = { table = "plot" }
    "plot.data" = { table = "data" }
    "plot.across_from" = { table = "across_from" }
    "plot.figures.*" = { table = "figure" }
    "stats" = { table = "stats" }
    "ranking" = { table = "ranking" }
    "report" = { table = "report" }
    "report.section[]" = { table = "section" }        # [[report.section]]: each entry of the array of tables
    "cluster" = { table = "cluster" }
    "cluster.*" = { table = "cluster", only = "CLUSTER_JOB_KEYS" }
    "heimdall" = { checked_by = "cli" }                # the CLI checks it against its parser (V188)
    "heimdall.*" = { checked_by = "cli" }
    ```

    Each entry's path is corrected to what the code reads at pickup. A pattern's `*` is one name, `[]` each entry of an array of tables, and `only` names a constant of `config`, read by the walk;
  - `schema.walk(data: dict, tree: str, where: str) -> dict[str, dict]`:
    - descends `data` table by table;
    - checks each table with `schema.check` under its entry's table;
    - refuses a table-valued key that is neither a key of its own table nor at a path of the tree, with `HeimdallError(f"unknown table '[{path}]'", where=…, hint=home_of(…))`;
    - returns, for each `extra` entry, its unknown keys keyed by path;
  - `config.parse` calls `schema.walk(raw, "errand", where)` once, after imports, vars and `-D`, and before building the model. The tools' check reads the returned extras for the folders' options;
  - every `schema.check` call in `config.py` and `sweep.py` that only checked a table's shape is deleted. A call that checks a value made by the loader, not read from the file, stays, with a comment saying so: `sweep.py`'s set page keys (`only=page_keys`) are a set's merged keys, not a file table.
- **Files:** `framework/schema/run.toml`, `framework/runner/schema.py`, `framework/runner/config.py`, `framework/runner/sweep.py`, `tests/runner/test_config.py`, `tests/runner/test_docs.py` (the reference is generated from `run.toml`, so `[tree]` is skipped by the generator or documented: `grep -n "sections" framework/runner/docs.py`).
- **Check:** `grep -c 'schema.check(' framework/runner/config.py` is at most 2, each with its comment; `(cd framework && python3 -m runner.docs)`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_identity_golden.py tests/runner/test_config.py tests/runner/test_docs.py`, then the fast suite.
- **Seam:** the fixture's configs load as before (the golden test). A scratch file with `[cfgs.x.typo] a = 1` is refused with `unknown table '[cfgs.x.typo]'`.
- **Blocked by:** round 06's close.
- **Log:** done (3622b25). The tree as built: errand (file, errand, cfgs.*, cfgs.*.cluster → cluster tree, tools.* extra, quantities.*, plot → plot tree, stats, ranking, report → report tree, cluster → cluster tree, heimdall checked_by cli); plot ("", data, across_from, figures.*); cluster ("", pre, finish with `only` as data; config.CLUSTER_JOB_KEYS reads it); report ("", section[], section[].plot → plot tree). Deviations: trees are mounted (`tree = …`) rather than repeated; a schema table with no tree walks alone (check_stats). `parse` walks a copy with top-level "default" left out of [plot]/[stats]/[ranking], as the readers take them. The check functions split into a table alone (walk + rules) and `*_rules` (parse, plotdoc). `_check_seed` and `_read_errand` went: `seed` has `min = 1`, `cfg.events` is `int|list`, `errand.events` a `hint` (new schema field; `min` now holds per list entry). `schema.check` left in config: 1 (a points row, commented); sweep keeps its two with a comment. `[plot].legend`'s special message went (V402 resolves round 06's logged contradiction). Seam: `[cfgs.x.typo]` → `unknown table [cfgs.x.typo]` (test_schema_walk). Fast suite before the test fixes: 2797 passed, 2 failed (both expected messages: test_layers' defaults, and test_status from 8db84ce), fixed.

## P1.2 A plot document is walked (I-161) · S
- **Acceptance:**
  - `[tree.document]` in `run.toml` holds a plot document's paths, as `plotdoc.load` reads them at pickup (its tables: `[plot]` and its subtables as in an errand file, `[from]` → `across_from`, `[stats]`, `[ranking]`, and the members' tables, `grep -n '\["' framework/runner/plotdoc.py` for what it reads). Each path is written to the log;
  - `plotdoc.load` calls `schema.walk(data, "document", f"{path}")` and then `config.check_plot(data["plot"], …)` for the class and value rules, as a config's load does. `plotdoc.py:885`'s own `schema.check` is deleted;
  - `schema.home_of` also searches the style keys: the keys `plot.validate` checks the style layers against (Paint's `base.toml` and `settings.toml`, through the loader `plot.validate` uses). So an unknown `[plot]` key that is a style key gets the hint `"'errors' belongs in [plot.style] curves.errors"`.
- **Files:** `framework/schema/run.toml`, `framework/runner/schema.py`, `framework/runner/plotdoc.py`, `framework/runner/plot.py` (if `validate`'s style loader is private, it becomes a function `home_of` can call), `tests/runner/test_plot.py`, `tests/runner/test_layers.py`.
- **Check:** `grep -n "schema.check" framework/runner/plotdoc.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_layers.py tests/runner/test_across.py`, then the fast suite.
- **Seam:** a scratch Run's `plot.toml` with `errors = "band"` under `[plot]` is refused by `plot --plan`, with the hint naming `[plot.style] curves.errors`. The same key at `[plot.style.curves] errors` draws.
- **Blocked by:** P1.1.
- **Log:** done (3622b25). [tree.document]: source, axes, quantities, members checked_by plotdoc; plot → plot tree; stats; ranking; from → across_from. plotdoc.load walks then the rules; load_across's own check went. home_of looks in base.toml's style keys (`schema.style_keys`) for a [plot] or figure key. Seam: test_a_style_key_under_a_documents_plot_is_refused_and_sent_to_the_style. Found: plotdoc.load already called check_plot (an earlier round), so I-161's open part was the hint.

## P1.3 The depth test · S
- **Acceptance:** a new test, `tests/runner/test_schema_walk.py`:
  - for each fixture config, it loads the raw tables and, for every table path found in them, writes a copy with `zz_unknown = 1` in that table, then loads the copy. Each load is refused, and its `where` names that table's path;
  - it does the same for a plot document written by planning a fixture Run in scratch;
  - a third case: a table-valued unknown key at each depth (`zz_unknown = { a = 1 }`) is refused as an unknown table.
- **Files:** `tests/runner/test_schema_walk.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_schema_walk.py`.
- **Seam:** the walk's `where`. Each refusal's `HeimdallError.where` is compared with the path of the table the key was written into, so a refusal raised from the wrong table fails the test. A copy with no unknown key loads clean.
- **Blocked by:** P1.2.
- **Log:** done (3622b25). tests/runner/test_schema_walk.py: every tree-placed table of every fixture errand file (128 cases with the document's), a scalar and a table each, the refusal's `where` compared with the table's place. A tool table is left out: its unknown keys are its folder's options (V422).
