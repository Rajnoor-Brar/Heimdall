# P2: the schema, `base.toml`, Paint and the runner hold the tree

Verified when the schema and `base.toml` are the tree P1 settled, Paint reads it, the runner reads it, and `explain` gives one answer per key.

## P2.1 The schema and `base.toml` · M
- **Acceptance:**
  - `framework/schema/run.toml`'s `plot` table and its subtables are P1's tree, each key's `doc` and `notes` carried with it;
  - `[tree.errand]` and `[tree.document]` (round 07) list the new subtables;
  - `schema.keys("figure")` inherits by the new paths;
  - `figure_classes.toml`'s key names are the new ones;
  - `src/Apps/Paint/base.toml` holds the same tree's look keys under the same paths, its header naming the tree;
  - `config.check_plot` and `plot.validate` read the new paths.
- **Files:** `framework/schema/run.toml`, `framework/schema/figure_classes.toml`, `src/Apps/Paint/base.toml`, `framework/runner/schema.py`, `framework/runner/config.py`, `framework/runner/plot.py`, `docs/reference/` (regenerated).
- **Check:** `(cd framework && python3 -m runner.docs)`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_docs.py tests/runner/test_schema_walk.py tests/runner/test_figure_classes.py`.
- **Seam:** the schema's tree, as its readers see it:
  - `test_docs.py`'s `test_every_setting_is_on_its_page` (`:161`) and `test_explain_answers_every_setting` (`:194`);
  - `heimdall explain` on three of P1's new paths (its first, middle and last rows), each printing its doc.
- **Blocked by:** P1.1, the developer's word.
- **Log:** done 2026-11-29.
  - `run.toml` was rewritten by `forge/scratch/09/schema_tree.py`. Its new tables are output, axes, axes_x, axes_y, curves, ratio and legend, with `data.use` added. `[plot.style]` and `[figure.style]` are gone. `[tree.plot]` mounts each table `with = "look"`, the look keys being base.toml's at the same path: the walk knows them (`schema.look_keys`, type "look"), and `plot.check_style` checks their values against base.toml.
  - `figure_classes.toml`: metric refuses `curves.band`, `ratio` (the whole table) and `curves.normalise`.
  - `config.TEXT_KEYS` holds the dotted text paths, and the class refusals read `schema.has_path`.
  - Decision: `axes.x.label` and `axes.y.label` are page keys, so `[plot]` and a set may set them too. One home, one meaning; a figure's label was the only one before.
  - Decision: `ratio` is a table: `ratio.show` switches the pad, and its look keys shape it. `explain plot.ratio` answers the table.
  - Decision: the editor schema (`run.schema.json`) gives each tree table its look keys (`_look_json`, `_with_look`), so a TOML editor completes them.
  - Decision: run.toml's note "refused by the mpl backend alone" on `style_file` was stale (the live mpl-backend doc lists it under No longer holds), and is gone. `docs/stable/internals/plot-backends.md`'s same claim was fixed in P4.2.
  - Check: `runner.docs` and `runner.schema` regenerated; test_docs, test_schema_walk and test_figure_classes give 817 passed.

## P2.2 Paint reads the tree · M
- **Acceptance:** `src/Apps/Paint/Style.hh`'s paths are the new ones (and `Draw.hh`'s, if it names a path), and Paint is rebuilt. Its page document (`Page.hh`'s keys) stays its own, written by the runner.
- **Files:** `src/Apps/Paint/Style.hh`, `src/Apps/Paint/Draw.hh` (if it names a path), and the C++ tests that name a style path (`grep -ln "Style\|base.toml" tests/cxx/*.cc`).
- **Check:**
  - the Paint rebuild, by its one target, as round 08's "How a step is done" says;
  - each C++ test that names a style path, built by its one target and run from `$HEIMDALL_FORGE/tests/`;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_paint.py tests/integration/test_paint_bins.py`, alone.
- **Seam:** `Paint.exe <page> --dump-style` (round 08's P1.1 seam), for a page of a fixture Run planned in scratch, prints the new paths, with the values `plot.style_of` gives for the same layers.
- **Blocked by:** P2.1.
- **Log:** done 2026-11-29.
  - Style.hh, Draw.hh, Font.hh, Page.hh and Transform.hh read `output.*` and `axes.<a>.scale`, `axes.<a>.ticks`. `base.toml`'s header names `[plot].style_file` and the tree.
  - Paint was rebuilt alone (`heimdall build --framework src/Apps/Paint.exe`, log in forge/scratch/09/paint_build.log). No C++ test names a style path (`grep -ln "Style\|base.toml" tests/cxx/*.cc` prints nothing).
  - The page document stays Paint's flat one (x_range, y_gutter, ratio, legend_header, fill_between), written from the tree by `plot.page_settings`.
  - Seam: a fixture Run drawn at `b173eec` (a worktree, then removed) and now gives 68 PNGs, Paint's and mpl's, byte for byte the same (`forge/scratch/09/{before,after}`, seam test `forge/scratch/09/test_zz_seam09.py`).

## P2.3 The runner and the fixtures read the tree · M
- **Acceptance:**
  - every reader in `framework/runner/` and `framework/plot/` of a moved key reads the new path. The candidates are listed with `grep -rnE "\"(x_range|y_range|x_gutter|y_gutter|ratio|formats|titles|legend_header|legend_metric|use_data|fill_between|root_style|style)\"" framework/runner/ framework/plot/` and each old path of P1's table, read one by one;
  - `style_of` (round 08) merges the tree;
  - the fixture's configs use the new paths. They change with the tests that need them (`invariants.md`), and the golden identity file is unchanged, because the look is not hashed.
- **Files:** `framework/runner/plot.py`, `framework/runner/plotdoc.py`, `framework/plot/mpl/backend.py`, `framework/plot/mpl/transforms.py`, `framework/plot/figures/*.py` (if they read `[plot]`), `tests/fixtures/work/configs/**/*.toml`, and the tests that write `[plot]` keys (`grep -rln "\[plot" tests/runner/ tests/integration/`).
- **Check:**
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_identity_golden.py`;
  - then the fast suite;
  - then the slow drawing suites alone (round 08's list, with `test_one_meaning.py` and `test_style_merge.py`).
- **Seam:** the drawn pages of a fixture Run are byte-identical in their PNGs at the round's starting commit and now (round 08's before-worktree pattern), because nothing changed but names.
- **Blocked by:** P2.2.
- **Log:** 2026-11-29, the fast suite pending.
  - Readers moved: `plot.py` (`check_figures` and the scan read `curves.band` through `schema.at_path`), `report.py` (the drawing's `output.formats`; `describe` prints dotted keys, `curves.normalise = "area"`), `config.py`, `house.py`, `complete.py`, `schema.py`, `sweep.py`, the mpl backend's docstring, base.toml's comment (no rebuild), the starter template and `framework/presets/*.toml`.
  - The fixture's ten configs were moved by the rewrite (`--files`), with the tests that read them; `test_identity_golden.py` and `test_library_key.py` pass (8 passed), so the look is not hashed.
  - **Decision: a nested `default` is unset.** `config._unset` strips `"default"` through `[plot]`'s tree tables (their names from base.toml's tree), as it did for flat keys; before, `axes.y.gutter = "default"` reached the drawing.
  - **Decision: a set's `curves` stays its curve filter.** A set's `curves` was its filter before the tree (`sweep.SET_KEYS`), so the tree's `[plot.curves]` cannot be written in a set. A set that tries is refused with a hint (`sweep._tree_hint`): a figure with `sets = ["<set>"]` takes the curves table. No work dir sets a set's band, between or normalise (read, not written).
  - **Decision: completion and explain know the tree.** `house.plot_paths()` lists `[plot]`'s paths with the look keys; `complete.schema_key` completes `plot.` from it, and `explain [plot.curves].normalise` reads as `plot.curves.normalise`.
  - **Decision: a plot table is never sent to a point row.** `schema.home_of` left out the `point` table for plot tables; an old `[plot.style]` was told to look in a point row.
  - **Finding fixed: plot-backends.md was stale.** It said the mpl backend refuses `root_style` and style keys, which round 08 made untrue; rewritten with the tree.
  - **The seam was not run as written.** Both trees draw with the one Paint.exe under `apps/`, which now reads the tree's paths, so the starting commit's runner cannot drive it, and a second Paint would mean building into live state. In its place: `test_one_meaning.py` and `test_paint.py` draw every look key through both backends at its new path, and the slow drawing suites draw the fixture's pages.

## P2.4 One answer per key · XS
- **Acceptance:**
  - `tests/runner/test_plot_tree.py` holds P1's table as `OLD_TO_NEW`. For each row, `heimdall explain <new>` prints the key, and `explain <old>` is refused as unknown. Its hint is whatever `did_you_mean` finds, and no table of old names is kept (scorched earth, round 03's rule in `code.md`): the table lives in the test and the rewrite only;
  - no two schema paths share a meaning: the test asserts each P1 row's new path is unique.
- **Files:** new `tests/runner/test_plot_tree.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot_tree.py`; `grep -rn "moved_from\|OLD_TO_NEW" framework/` prints nothing.
- **Seam:** `OLD_TO_NEW` against the schema. Every new path is a key `schema.keys` knows, and no old path is.
- **Blocked by:** P2.3.
- **Log:** done 2026-11-29.
  - `tests/runner/test_plot_tree.py` holds `OLD_TO_NEW` (89 rows) and gives 92 passed. `plot.ratio` and `figure.ratio` are tables now (`TABLE_NOW`), so explain answers them as tables. `grep -rn "moved_from\|OLD_TO_NEW" framework/` prints nothing.
  - Decision: `heimdall explain` answers a plot path by the tree alone (`house._plot_lines`), refusing any path the tree lacks with a did_you_mean over its paths. Before, `explain plot.style.text.legend` was answered by the last key alone.
