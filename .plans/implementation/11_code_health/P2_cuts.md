# P2: the cuts

What P1.1 decided is the list. These steps name the cuts the plan's job maps give at `fc70439`. Where the code at pickup differs, P1.1's list wins, by [the cut rule](00_Plan.md#the-cut-rule).

Every cut follows [the index's step](../00_Index.md#how-a-step-is-done):
- one module a commit;
- each new name ranked in `framework/runner/__init__.py`'s `RANKS`;
- every importer and test patch re-pointed (rule 5);
- `tests/runner/test_imports.py` green.

## P2.1 `report.py` · M
- **Acceptance:** five new modules, each importing only those above it in this list:

  | Module | Takes (rows of the job map) | Notes |
  |---|---|---|
  | `report_sources.py` | sources and recipes (`Source`, `sources`, recipes, `load_recipe`, `write_recipe`, `key_value`, `split`) | |
  | `report_plan.py` | a recipe into a `Plan` (`Given` … `Plan`, `resolve`, `listing`, `starter`) | |
  | `report_place.py` | placing (`_layout` … `Prose`) | |
  | `report_tex.py` | LaTeX (`_preamble` … `_tex`, with `highlight`) | |
  | `report_html.py` | HTML (`_highlight_html`, `_given_html`, `shown_text`, `_index`) | imports `report_tex` only if `_highlight_html` calls `highlight` |

  - `report.py` keeps `build`, `_draw_for` and their helpers, and the module docstring, which is split so that each module's docstring opens on its own job;
  - all six are rank 4, as `report` is today. The rank test reads only ranks, so the chain order is checked by the cycle test;
  - each module under 800 lines. `report_plan.py` (about 850 lines at `fc70439`) takes "One job:" if it stays over.
- **Files:** `framework/runner/report.py`, the five new modules, `framework/runner/__init__.py`, and every importer (`grep -rn "report\.\(resolve\|sources\|recipes\|recipe_of\|load_recipe\|write_recipe\|listing\|starter\|Plan\|Source\|highlight\|shown_text\)\b" framework/ tests/`).
- **Check:**
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_report.py tests/runner/test_report_build.py tests/runner/test_imports.py`;
  - then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_report_draw.py`, alone.
- **Seam:** `build`'s callers. `test_report.py`, `test_report_build.py` and `test_report_draw.py` pass. Only imports and patch targets change in a test (rule 5): `git diff -U0 <the step's base commit> -- tests/ | grep '^[-+][^-+]' | grep -v 'import\|patch\|monkeypatch'` prints nothing.
- **Blocked by:** P1.2.
- **Log:**
  - 2026-11-29: `4cbbf52`. `report_sources` 517 lines, `report_plan` 906 (its docstring opens "One job:"), `report_place` 622, `report_tex` 274, `report_html` 117; `report.py` keeps 194. `report_plan` also takes `chosen`, `_fell`, `_fell_lines`, `drawings_root` and `_drawing_name`, which lower modules use (rule 1). Moved by `forge/scratch/11/move.py`, which re-points callers and string patch targets; two test patches were moved by hand (`test_plot.py`'s `report_plan.planned`, `test_report.py`'s `report_place.statstable`). The rank table in `runner.md` gained the five rows. `test_report_draw.py`, alone: 5 passed.

## P2.2 `config.py`, and `parse` in steps · M
- **Acceptance:**
  - **`config.py`** keeps the model, load and `parse`. The rest moves:

    | Module | Rank | Takes |
    |---|---|---|
    | `config_chain.py` | 1 | layers and the chain |
    | `config_imports.py` | 1 | presets, imports and vars |
    | `config_check.py` | 1 | the checkers left after rounds 06 and 07 (at `fc70439`: `check_meta`, `check_cluster`, `check_stats`, `check_ranking`, `check_stats_key`, `check_report` and `check_plot`, with round 07's `check_figure`) |

    `check_tag` stays in `config.py`, since every module uses it. Where `config.parse` calls `config_chain`, the model classes go below it (rule 2): to `config_model.py` (rank 1), re-pointed everywhere.
  - **`config.parse`** (272 lines at `fc70439`) becomes one function per table it reads, each under 80 lines (I-21), with `parse` calling them in order.
- **Files:** `framework/runner/config.py`, new `config_chain.py`, `config_imports.py`, `config_check.py` and, if needed, `config_model.py`, `framework/runner/__init__.py`, and every importer and test patch (`grep -rn "config\.\(check_\|resolve_chain\|apply_sets\|presets_\|preset_\|with_vars\|load\b\|Errand\|Configuration\|Tool\|Quantity\)" framework/ tests/`).
- **Check:**
  - an `ast` walk, `$HEIMDALL/forge/scratch/11/long.py PATH…`, prints each function over 80 lines in the files given. For `framework/runner/config*.py` it prints nothing, or each function left is named in the log with why;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_identity_golden.py tests/runner/test_library_key.py tests/runner/test_imports.py tests/runner/test_layers.py`;
  - then the fast suite.
- **Seam:** `test_identity_golden.py` (the moved code hashes as before) and `test_layers.py` (the chain) pass. Only imports and patch targets change in a test (rule 5): `git diff -U0 <the step's base commit> -- tests/ | grep '^[-+][^-+]' | grep -v 'import\|patch\|monkeypatch'` prints nothing.
- **Blocked by:** P2.1.
- **Log:**
  - 2026-11-29: `config_model` 379 lines, `config_chain` 334, `config_imports` 531, `config_check` 370; `config.py` 475. The plan kept the model in `config.py`; `config_chain` needs it, so it went down to `config_model` (rule 2), and `check_mark` (round 10's `check_tag`) with it. `config.py` keeps `load`, `parse` and the folder imports that call `_load` again (`_shared_folders`, `_folders`).
  - `parse` (250 lines) is now 30, calling in order `_walked` (the schema walk, `[file.meta]`), `_errand_table`, `_quantities` (with `_quantity`, one table), `_tools`, then `_configuration` for each configuration (with `_axes`), `_check_runs`, `_checked_rules` and `_check_named`. The closures `inherited` and `merged` became `_Layered`, which keeps `origins`; what every configuration reads against is `_Shared`. Checked by diffing the statements of the old `parse` against the new functions: each line not in both is a rename of a variable to its holder's field.
  - `long.py`: nothing for `config*.py`; on `HEAD`'s `config.py` it printed `parse 250` (its seam). Goldens, library key, imports, layers and `test_config.py`: 87 passed. The rule-5 seam: the four lines it prints are re-pointings of `config.` to `config_imports.`, whose new lines the `grep -v import` drops.

## P2.3 `plot.py`, and `_pages` in stages · M
- **Acceptance:**
  - **`plot.py`** keeps pages, figures, backends, painting and drawing. The rest moves:

    | Module | Takes |
    |---|---|
    | `plot_style.py` | style, with round 08's `style_of` |
    | `plot_data.py` | data |
    | `plot_pages.py` | pages |
    | `plot_checks.py` | figure checks, if round 07 left them in `plot.py` |
    | `overlay.py` | `heimdall overlay`'s files (`cli.cmd_overlay` calls `overlay.files` and `overlay.is_plot_file`, the one rename this round makes, since a private name called from another module is no longer private) |

    Each is rank 4, and each joins `PLOT_DOMAIN` in `test_imports.py` when it names a tool folder.
  - **`_pages`** (276 lines at `fc70439`, in `plot_pages.py` after the move) becomes named stages, one function each, each under 80 lines, with `_pages` calling them in order. At `fc70439` its seams are:
    1. the members' objects read (`everyone`, `raws`, `variants`);
    2. the objects claimed by the figures, and the implicit figure's (`claimed`, `[plot].objects`);
    3. the reference data and the bands (`data`, `band_of`);
    4. the texts each member's labels read (`known`, `texts_of`);
    5. the cells and where each page goes (`cells`, `located`, `place`, `written`);
    6. the pages made: each figure's own cells, then the rest (`own`, `todo`);
    7. the overlays (`kind == "overlay"`, V51).
  - **The nine nested closures** (`fulls`, `band_of`, `page_fill`, `cells`, `located`, `curve_fill`, `place`, `written` and `chosen_objects`) become module functions. What they share goes in one private dataclass, `_Paging`, built by stage 1 and grown by each stage, with no field set twice. Their bodies change only in reading `paging.<x>` where they read a closed-over name.
  - **I-42's "near-duplicate loops":** where two stages' loops differ only in the figure class they serve (stage 6's own cells and the rest, stage 7's overlays), one function takes the class.
- **Files:** `framework/runner/plot.py`, new `plot_style.py`, `plot_data.py`, `plot_pages.py`, `plot_checks.py` and `overlay.py`, `framework/runner/cli.py` (`cmd_overlay`), `framework/runner/__init__.py`, `tests/runner/test_imports.py` (`PLOT_DOMAIN`), and every importer and test patch (`grep -rn "plot\.\(base_style\|house_style\|errand_style\|style_of\|merge_style\|objects_of\|convert\|merge\b\|Member\|recorded\|pages\|compare_pages\|merged_curves\|_pages\|check_figures\|files\|_is_plot_file\)" framework/ tests/`).
- **Check:**
  - `long.py framework/runner/plot*.py framework/runner/overlay.py` prints nothing, or each function left is in the log with why;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_plan.py tests/runner/test_imports.py`;
  - then the fast suite;
  - then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_heimdall_plot.py tests/integration/test_plot_stage.py tests/integration/test_paint.py`, alone.
- **Seam:** the pages that `plot --plan` lists for a fixture Run are the same list before and after (the `plan_lines` of `test_plan.py:354`'s document), and `test_plot.py`'s page tests pass unchanged.
- **Blocked by:** P2.2.
- **Log:**
  - 2026-11-29: `4002087` (the move) and `c5d40e5` (`_pages`). `plot_figures` 194 lines, `plot_style` 364, `plot_data` 256, `plot_checks` 433, `plot_pages` 730, `overlay` 126; `plot.py` keeps 599. `overlay` sits above `plot` (it calls `_paint` and `write_index`). `plot_data` names `App_yd2rt`, so it joined `PLOT_DOMAIN`.
  - move.py's misses, fixed by hand and in the tool: `cli.py`'s parenthesised `from . import (…)` was not re-pointed (`validate`, `check_figures`, `check_texts`, `recorded`, `FORMATS`, `files`, `is_plot_file`); a TOML key in text (`[plot.figures.f]`, `"plot.figures.tails"`) was re-pointed as if it were `plot.figures`, in four tests; and three of `test_paint.py`'s function-local imports were dropped. `forge/scratch/11/attrs.py` (every `module.X` its module does not define) and `scope.py` (a module name used with no import in scope) found them, and print nothing now. Patch targets moved: `plot_figures.figures` and `._parsed`, `plot_checks.check_texts`.
  - `_pages` (279 lines) is seven stages over `_Paging`: `_read_members`, `_claim`, `_texts`, `_check_types`, `_todo` (with `_cells` and `_set_cells`), `_object_pages` (with `_reference`, the data converted once), `_overlay_pages`; the nine closures are module functions. The near-duplicate loops: stage 6's own cells and the rest were already one `todo` list, and the overlay loop differs from the object loop in more than the figure class (its objects, labels and band), so they stay two functions sharing `_cells`, `_located` and `_written`.
  - The seam: `plan_lines` never calls `_pages`, so the plan's seam proves nothing about it. Instead, the drawing suites (`test_plot_stage`, `test_paint_bins`, `test_heimdall_plot`, `test_paint`) were run before and after, and every `.toml` they wrote under the scratch cache and results was hashed: 641 files, the same but for three Runs' `plot.toml`, whose `written` timestamp differs. Drawing suites: 172 passed and 11 failed before (the dropped imports), then 113 passed in `test_paint`; after `_pages`: 183 passed. `long.py`: nothing for `plot*.py` and `overlay.py`.

## P2.4 `plotdoc.load_across` in stages · S
- **Acceptance:** `plotdoc.load_across` (145 lines at `fc70439`) becomes named stages, one function each, each under 80 lines, with `load_across` calling them in order. At `fc70439` its seams are:
  1. the Runs found and loaded (`[from].runs`' globs);
  2. their event counts and the ignored quantities (`[from].ignore`, V224);
  3. the quantities across the Runs, with the `@tag` and label axes;
  4. the members, each `<R>__<point>`, with `prefer`;
  5. the merged `Doc` and its `DocConfiguration`.
- **Files:** `framework/runner/plotdoc.py`. No test names `load_across` at `fc70439`; it is reached through `plotdoc.load` (`:688`) for an across document.
- **Check:**
  - `long.py framework/runner/plotdoc.py` prints nothing, or each function left is in the log with why;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_across.py tests/runner/test_rank_cli.py tests/runner/test_statstable.py`;
  - then the fast suite.
- **Seam:** an across document's load. A test added to `test_across.py` loads one of its across documents with `plotdoc.load` and compares the members' names and the quantities' names, sorted, with a list written into the test from the run at the step's base commit.
- **Blocked by:** P2.3.
- **Log:**
  - 2026-11-29: `load_across` (144 lines) is `_runs_loaded`, `_values_across`, `_quantities_across`, `_members_across` (with `_member_across`, one member) over `_Across`, then the merged `Doc`. The seam test `test_an_across_documents_members_and_quantities_are_as_they_were` has four Runs (two of one mark and label, one of another sweeping two axes, one sweeping the event count and never naming the generator); its `SEAM` was printed by the code before the cut. `test_across.py`, `test_rank_cli.py`, `test_statstable.py`: 69 passed. `long.py framework/runner/plotdoc.py`: nothing.

## P2.5 Identity apart (I-50, N10) · S
- **Acceptance:**
  - **`framework/runner/identity.py`** (rank 2) holds `identity`, `identity_parts`, `seed_rule`, `manual_seed_of`, `seed_of` and `seed_basis`, moved whole from `record.py` with the imports they need. `assign_seeds`, `_library_seed` and `_recorded_seed` stay in `record.py`, which imports `identity`.
  - **Its docstring's first sentence:** "One job: what a point's identity and its seeds hash. Frozen: a change reruns every point it touches, and is the developer's to order (docs/rules/invariants.md)."
  - **`docs/rules/invariants.md`'s first "Ask first" item** says `identity.identity_parts` and `identity.seed_basis` where it says `record.…` (N10). Nothing else in the file changes.
  - **`docs/stable/internals/identity.md`** is not edited. The live doc's **Stable pages need** names its four uses.
- **Files:**
  - `framework/runner/record.py`, new `framework/runner/identity.py`, `framework/runner/__init__.py`, `docs/rules/invariants.md`;
  - every importer: `grep -rln "record\.\(identity\|identity_parts\|seed_rule\|manual_seed_of\|seed_of\|seed_basis\)\b" framework/ tests/`, and `grep -rn "from .record import\|from runner.record import" framework/ tests/` for the names imported bare.
- **Check:**
  - `grep -n "^def identity_parts\|^def seed_basis\|^def seed_of" framework/runner/record.py` prints nothing;
  - `git diff --stat tests/golden/` prints nothing;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_identity_golden.py tests/runner/test_library_key.py tests/runner/test_seeds.py tests/runner/test_why.py tests/runner/test_imports.py`;
  - then the fast suite.
- **Seam:** `test_identity_golden.py`, with `git diff --stat tests/golden/` empty: no hash moved.
- **Blocked by:** P2.4.
- **Log:**
  - 2026-11-29: `identity.py` (rank 2) holds `identity`, `identity_parts`, `seed_rule`, `manual_seed_of`, `seed_of` and `seed_basis`, its docstring the plan's sentence with the identity bullet `record.py`'s docstring had; `record.py` keeps `assign_seeds`, `_library_seed`, `_recorded_seed`, `why` and the identity record. `invariants.md`'s first Ask-first item says `identity.identity_parts` and `identity.seed_basis`, nothing else changed. `identity.md` is edited too, against the plan (this session may edit stable pages): its five `record.` names are `identity.`'s, and `identity.py` is in its `code:`.
  - The function `identity` shares its module's name: callers say `identity.identity(plan)`. No function binds a local `identity` and reads the module (checked by an `ast` walk). move.py missed five uses (`session.py`'s parenthesised import, and `[record.identity(` after a `[`, which its TOML-key guard skipped; the guard now looks for a `]` after the dotted chain instead).
  - `grep -n "^def identity_parts\|^def seed_basis\|^def seed_of" framework/runner/record.py`: nothing. `git diff --stat tests/golden/`: nothing. Goldens, library key, seeds, why, imports, sweeps and marks: 122 passed (with the rank then added).
  - `runner.md` was over its 12000 bytes with the new rows: a family cut from one file is now one row naming each module, and `test_the_rank_table_is_the_runners` reads every module a row's first cell names.

## P2.6 The rest, and `test_sizes.py` · M
- **Acceptance:**
  - **Each other file P1.1 listed** is cut as P1.1 wrote, or opens with its "One job:" sentence. At `fc70439` these are:
    - `cli.py`: the parser, `parser()` and `parse` … `config_flags`, moves into `parser.py` (rank 5) if `cli.py` is still over 800 lines after round 05's `session.py`;
    - `tools.py`, `house.py`, `sweep.py`, `execute.py`, `runs.py` and `watch.py`;
    - `plotdoc.py` and `record.py`, if still over;
    - `stats/ranking.py` and `plot/figures/bars.py`.
  - **New `tests/runner/test_sizes.py`** fails on each `.py` file of `framework/` over 800 lines whose module docstring's first sentence does not start "One job:", unless the file is in `LEFT`. `LEFT` is a dict of path → reason, holding P1.1's blocked cuts only, and it may be empty.
- **Files:** those modules, new `tests/runner/test_sizes.py`, `framework/runner/__init__.py`, and every importer and test patch.
- **Check:**
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_sizes.py tests/runner/test_imports.py tests/runner/test_identity_golden.py`;
  - the fast suite;
  - then the slow suite, alone.
- **Seam:** `test_sizes.py` fails on the tree as it stood before P2.1. Paste that failure's list into the log.
- **Blocked by:** P2.5.
- **Log:**
  - 2026-11-29, the cuts, each moved by `move.py` and checked by `scope.py` (a module name used with none imported), `attrs.py` (a `mod.X` that `mod` does not bind), `fromcheck.py` (a `from .M import X` that `M` does not bind) and `undef.py` (a global read and never bound):
    - `b715213` tools: `tools_packages`, `tools_folders`, `tools_cards`, `tools_point`, `tools_argv`, `tools_check` (rank 2);
    - `0d1d5f3` session: `session_plan`, `session_jobs`, `session_signals`, `session_queue` (rank 5); `c725911` re-points `post.py`'s one annotation that still said `tools.PointPlan`;
    - `d85f604` house: `house_render`, `house_explain`, `house_status` (with `runs`' listing, `show`, `log` and `mark`'s lines), `house_clean`; `house.py` keeps `ls`, 114 lines. A patch of `house.wants_colour` with itself, a no-op, is gone;
    - `fe47f27` `watch_reducer` (4), `record_snapshot` (3), `sweep_sets` (1), `runs_recorder` (1), `execute_prelim` (3). `record_snapshot` and `sweep_sets` import their old file, not the other way (P1.1 had them below): the snapshot needs `record`'s `FORMAT`, `git_state`, `now` and `write_atomic`, the sets `sweep`'s points and pages, and neither old file uses what moved. `sweep_sets` is 858 lines and opens "One job:" (a set's spec, looks, merges and cells). `record.config_name` and `from .record import config_name` were `paths.config_name` re-exported: they say `paths` now;
    - `43e8634` cli's handlers: the parser binds none, `_main` calls `HANDLERS[args.command]`, `test_one_cli.py` checks the table and that no subparser has a `handler` default; `9f98c16` cli: `cli_parse`, `cli_plot`, `cli_runs`, `cli_house`; `cli.py` keeps `HANDLERS`, `_main`, `run`, `cluster` and the small commands, 417 lines. `cli.drawing` and `cli.write_documents` in tests were `stages`' names re-exported: they say `stages`.
  - `c8d51f9` (and with each cut since): each doc and comment naming a moved name at its old module (`session.build_plans`) names its new one (`docnames.py`; TOML keys such as `plot.axes` are left).
  - The patch rule held each time: a patch goes where the code looks the name up, both modules where it is read in each (`live`, `refusals`, `build_plans`, `run_ref`).
  - "One job:" opens `stats/ranking.py`, `plotdoc.py` and `plot/mpl/backend.py`, with P1.1's sentences; `report_plan.py` and `sweep_sets.py` already did.
  - **`bars.py` is `LEFT`, against P1.1's cut:** it is a plugin loaded by its path (`plugins.load`, statstable's `CODE_FILES`), not imported as a module, so a cut is a second plugin file the loader would have to know, and its tests reach its private names through `bars.`. The reason is `LEFT`'s value.
  - `tests/runner/test_sizes.py`: `oversized(root)`, and a test that `LEFT` holds only files still over. `docs/rules/code.md` gains the rule, and `runner.md`'s family sentence names the test.
  - Seam: `oversized` on `65c84b8`'s framework/ (extracted by `git archive` into `forge/scratch/11/before/`) lists 15, P1.1's 16 less `bars.py`:
    `plot/mpl/backend.py` 946, `runner/cli.py` 2435, `runner/config.py` 1945, `runner/execute.py` 907, `runner/house.py` 1342, `runner/plot.py` 2475, `runner/plotdoc.py` 1001, `runner/record.py` 996, `runner/report.py` 2476, `runner/runs.py` 922, `runner/session.py` 1414, `runner/sweep.py` 988, `runner/tools.py` 1709, `runner/watch.py` 1004, `stats/ranking.py` 1153.
  - Imports a cut left unused were removed; older unused ones (`argparse` in tests, `statstable`'s names) are P4's.
