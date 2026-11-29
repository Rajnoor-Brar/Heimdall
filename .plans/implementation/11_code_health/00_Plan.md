# Round 11: one job a file; caches; the sweep again

Stage 3, for an agent that cannot ask. Sources, from [the restructure audit](../../audits/restructure/00_Index.md) and `Issues.md`:
- the audit's 7.1 (the files still over 800 lines), 7.2 (caches) and 7.3 (the sweep, now that the legacy layer is gone);
- the issue I-50, as far as it reaches;
- the line of I-42 that round 07 postponed (`plot._pages` and `plotdoc.load_across`);
- I-21's "`config.parse` split after".

Written 2026-11-16 against `fc70439`. **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 10's close.

Ten rounds change these files first. Every line number here is `fc70439`'s, and P1 measures again. The job maps below show where each file's seams were at `fc70439`. P1.1 redraws them on the code as it stands at pickup, by [the cut rule](#the-cut-rule).

## The gate

From [the index](../00_Index.md):
- Q7.x as the audit proposes;
- G8's order: this round is last, so it cuts the code as the others left it;
- N10: the identity module's name in `invariants.md`;
- N11: `cli._options()` cached, beyond the audit's 7.2, which proposed leaving it.

## Found while planning (at `fc70439`)

- **7.1:** 15 files over 800 lines (`find framework -name '*.py' | xargs wc -l | awk '$1>800'`):

  | File | Lines |
  |---|---|
  | `runner/cli.py` | 4,333 |
  | `runner/plot.py` | 2,471 |
  | `runner/report.py` | 2,470 |
  | `runner/config.py` | 2,072 |
  | `runner/migrate.py` | 1,720 (round 03 deletes it) |
  | `runner/tools.py` | 1,718 |
  | `runner/house.py` | 1,233 |
  | `stats/ranking.py` | 1,156 |
  | `runner/plotdoc.py` | 1,042 |
  | `plot/figures/bars.py` | 1,030 |
  | `runner/record.py` | 993 |
  | `runner/sweep.py` | 968 |
  | `runner/execute.py` | 907 |
  | `runner/runs.py` | 889 |
  | `runner/watch.py` | 822 |

  Rounds before this one already take some of it:
  - round 01 takes the queue out of `cli.py` (`jobqueue.py`);
  - round 03 deletes `migrate.py` and `cli.py`'s `cmd_migrate`…`migrate_layout` (`:3463-3716`);
  - round 04 takes `run_stages` into `stages.py`, and the statistics into `measure.py` (`plot.py:1849-1862`, `:2108-2272`);
  - round 05 takes the orchestration into `session.py`, and `RunRequest` into `request.py`;
  - round 08 adds `palettes.py`.
- **The rank check names a module by its first segment.** `tests/runner/test_imports.py`:
  - `runner_imports` (`:24-41`) keeps `module.split(".")[0]`;
  - the three graph tests glob `RUNNER.glob("*.py")` (`:45`, `:51`, `:81`).

  So a module in a subpackage is not ranked, and an import of `.draw.report_tex` counts as `draw`. `RANKS` is in `framework/runner/__init__.py:8-16`.
- **`PLOT_DOMAIN = {"plot", "plotdoc", "labels", "hepfiles"}`** (`test_imports.py:100`) exempts the plot modules from `test_the_core_names_no_tool`. A module cut from `plot` that names a tool folder must join it.
- **`report.py`'s six jobs** (its docstring, `:1-19`, and its top-level names):

  | Lines | Job | Names |
  |---|---|---|
  | `:81-500` | sources and recipes | `Source`, `sources`, `recipe_of`, `recipes`, `load_recipe`, `write_recipe`, `key_value`, `split` |
  | `:501-1350` | a recipe into a `Plan` | `Given`, `Figure`, `SetHead`, `Grid`, `Part`, `Bars`, `Section`, `Drawing`, `Look`, `Plan`, `resolve`, `listing`, `starter` |
  | `:1351-1907` | placing | `_layout`, `Placed`, `_Build`, `Typeset`, `_measuring`, `_place`, `Prose` |
  | `:1908-2156` | LaTeX | `_preamble` … `highlight` (`:2012`) … `_tex` |
  | `:2157-2257` | HTML | `_highlight_html`, `_given_html`, `shown_text`, `_index` |
  | `:2258-2470` | drawing for the report, and `build` | `_draw_for`, `_settle`, `_fell*`, `_pages_of`, `build` |

  `tests/runner/test_report.py` patches `report.highlight` (7 uses) and `report.shown_text` (3).
- **`plot.py`'s jobs:**

  | Lines | Job |
  |---|---|
  | `:67-204` | pages, figures and backends |
  | `:205-435` | style: `base_style`, `check_style`, titles, fills, `merge_style`, `house_style`, `errand_style`, `for_root` |
  | `:436-681` | data: `objects_of`, `convert`, `data_source`, `merge`, `Member`, `recorded`, `drawable`, `layered`, `endpoints` |
  | `:682-1338` | pages: `pages`, `compare_pages`, `merged_curves`, `point_yodas`, `_pages` (`:941`, 276 lines), `metric_pages` |
  | `:1339-1660` | figure checks: `check_figures`, `compared`, `check_texts`, `page_settings`, `chosen` |
  | `:1662-1828` | painting: `_paint`, `_paint_batch`, `write_index` |
  | `:1829-2107` | drawing: `draw`, `_draw_stage`, `plan_lines`, `sheet`, `write_sets_index` |
  | `:2108-2272` | statistics (round 04's) |
  | `:2278-2471` | `heimdall overlay`: `_draw`, `_is_plot_file`, `_root_curves`, `files`, called by `cli.cmd_overlay` (`:2140`) |

- **`config.py`'s jobs:**

  | Lines | Job |
  |---|---|
  | `:33-198` | the model: `check_tag`, `Tool`, `Quantity`, `Configuration`, `Errand` |
  | `:199-528` | layers and the chain: `_layers`, `resolve_chain`, `_sweeps`, `apply_sets` |
  | `:529-777` | the table readers: `_figure`, `_table`, `_stats_entry`, `_report` |
  | `:778-874` | presets |
  | `:875-1172` | imports |
  | `:1173-1264` | vars |
  | `:1265-1681` | load and `parse` (`:1405`, 272 lines) |
  | `:1682-2072` | the checkers: `check_meta`, `check_cluster`, `check_stats`, `check_ranking`, `check_stats_key`, `check_report`, `check_plot` |

- **`cli.py`'s parser:**
  - `parser()` is `:53-489`;
  - `parse`, `_options`, `_flag_value`, `heimdall_flags` and `config_flags` are `:3819-3994`.
- **I-50's identity** at `record.py`:
  - `identity` (`:73`), `identity_parts` (`:78`), `seed_rule` (`:162`), `manual_seed_of` (`:170`), `seed_of` (`:189`) and `seed_basis` (`:194`) read only a `PointPlan`, `json`, `hashlib`, `HeimdallError` and `tools.DEFAULT_SEED_RANGE`;
  - `assign_seeds` (`:211`) and its helpers `_library_seed` and `_recorded_seed` read `is_complete` and `provenance_file`, so they are record work and stay.

  `record.identity_parts` and `record.seed_basis` are named by:
  - `docs/rules/invariants.md` (the first "Ask first" item);
  - `docs/stable/internals/identity.md` (4 uses);
  - `cli.py`, `library.py`, `post.py` and `serials.py`;
  - 22 test files (`grep -rln "record\.\(identity\|seed_\)" tests/`).
- **7.2:**
  - `plot.base_style()` parses `base.toml` at each call (`:205`, 7 lines);
  - `house_style()` reads and checks both `style.toml` files (`:382`), and `errand_style` calls it (`:398`);
  - `cli._options()` builds the whole parser at each call (`:3873`).

  Round 07 already caches `figures(errand)` once a drawing, and round 01 makes the `stop` socket query once.
- **The live doc** is new: `docs/live/` holds only `README.md` at `fc70439`.

## The cut rule

P1.1 applies it to each file over 800 lines, and P2 carries it out.

1. **A cut follows a job:** a row of the job maps above, as the file stands at pickup. The names in that row move, with each private helper that only they call (an `ast` call graph, written to `$HEIMDALL/forge/scratch/11/calls.py`). A helper called from two new modules goes to the lower one.
2. **Types go down:** a class used by two new modules goes to the lowest of them.
3. **No cycle:** the new modules form a chain, each importing only lower ones. A cut that would need a deferred import to break a cycle is not made.
4. **The names are flat,** for the package each will join under I-50: `report_*`, `plot_*`, `config_*`. A new name is given a rank from its imports, in the same commit.
5. **Callers are re-pointed, not re-exported:** no `from .report_tex import *` in `report.py`. Every importer and every test patch of a moved name is changed in the move's commit (`grep -rn "<module>\.<name>\b" framework/ tests/`).
6. **The aim:** each file of `framework/` is under 800 lines, or its docstring's first sentence starts "One job:" and is true. When neither can hold (a cut is blocked by rule 3), the file goes in `tests/runner/test_sizes.py`'s `LEFT` table with its reason, for the review to see.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the measure](P1_measure.md) | every file over 800 lines is listed with its cuts; the rank check reads subpackages | round 10's close | S |
| [P2 the cuts](P2_cuts.md) | `test_sizes.py` passes; identity apart; `_pages`, `load_across` and `config.parse` in named stages | P1 | L (six steps, M at most) |
| [P3 caches](P3_caches.md) | `base.toml` and the house styles are read once per change; the parser is built once | P2 | S |
| [P4 the sweep, the doc](P4_sweep.md) | each unused name is settled; each legacy marker is read; the live doc holds the last state | P3 | S |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **Every cut is a move:** the same functions, with the same names and bodies, and the same tests passing, but for where they import and patch. Three changes are more than a move, and each has its own step:
  - `config.parse` (P2.2), `_pages` (P2.3) and `load_across` (P2.4) are split into named stages;
  - `plot._is_plot_file` becomes `overlay.is_plot_file` (P2.3), since `cli` calls it from outside its module.
- **The golden identity tests run at every commit:** `tests/runner/test_identity_golden.py` and `tests/runner/test_library_key.py`.
- **The live doc** is `docs/live/code-health.md`, with:
  - `id: live-code-health`;
  - `affects: runner, identity, caches`;
  - `issue: I-50`.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| Flat or subpackages | **flat cuts** in this round, named for the package they will join. The rank check is made ready for subpackages (P1.2) | the earlier rounds cut flat. Moving every module into packages is I-50's own round ([Postponed](Postponed.md)) |
| Identity apart | `identity.py` (rank 2) holds `identity`, `identity_parts`, `seed_rule`, `manual_seed_of`, `seed_of` and `seed_basis`. `assign_seeds` stays in `record.py` | I-50: "apart and frozen". `assign_seeds` reads records (`_recorded_seed`), so moving it would make a cycle |
| `invariants.md`'s names | N10: its first "Ask first" item says `identity.identity_parts` and `identity.seed_basis`, in P2.5's commit, and nothing else in the file changes | the rule names functions that move. A stale rule is the worst kind of stale doc |
| Report's cut | five modules: `report_sources`, `report_plan`, `report_place`, `report_tex` and `report_html`. `report.py` keeps `build` and the drawing for the report | the six rows of its job map. The types (`Plan`, `Section`, `Source`) sit low enough that the chain has no cycle |
| A file over 800 lines with one job | kept, with "One job: …" as its docstring's first sentence | 7.1's check |
| Caches | `functools.cache` over a loader keyed by `(path, st_mtime_ns)` | 7.2. A file edited during a session is read again |
| `cli._options()` cached (N11) | yes, under `functools.cache` | 7.2 proposed "the rest left", but `_options()` builds the whole parser at each call, and `heimdall_flags` (`cli.py:3922`) and `config_flags` (`:3978`) call it once each, on top of `parse`'s own parser: three parser builds for a command, against I-167's "the parser is half of a short command" |

## Always / Never

- **Always:** run the golden identity tests after each move of a module that imports `record`, `tools` or `config`.
- **Never:**
  - change a function's body or name in a move, beyond the three changes above (rounds 06 and 10 did the names);
  - leave a re-export shim;
  - change what `identity_parts`, `seed_basis` or `seed_of` compute.

## Progress

| Phase | Status |
|---|---|
| P1 | done (2026-11-29) |
| P2 | done: P2.1 to P2.6; bars.py LEFT (Implementation_Notes) |
| P3 | done (the key is the text, not the mtime: P3_caches) |
| P4 | done (`3a7e66b`, `642d2f7`, `6cc8b8a`, `e8d4f6b`). Fast 3128 passed, 11 skipped; slow 180 passed, 2 xfailed. Golden and library key green throughout. Round 11 built: next, its review by another session |

## The ledger

| Audit or issue item | Step |
|---|---|
| 07 7.1: files with more than one job | P1.1, P2.1–P2.6 |
| 07 7.1 check: no file over 800 lines without its one-job sentence; the ranks hold | P1.2, P2.6 (`test_sizes.py`) |
| 07 7.1: `config/check.py` from the schema walk | P2.2 (`config_check.py`, flat) |
| 07 7.1: `report/{tex,html}.py` | P2.1 (`report_tex.py`, `report_html.py`, flat) |
| 07 7.1: `stage/…` and `queue.py` | round 04 (`stages.py`, `measure.py`), round 01 (`jobqueue.py`) |
| 07 7.2: `base_style`, `house_style` | P3.1 |
| 07 7.2: `figures(errand)` | round 07's P3.1 |
| 07 7.2: `cli._options()` | P3.1 |
| 07 7.2: `stop -i`'s double socket query | round 01's P4.1 |
| 07 7.2 check: a profile of `plot AER --plan` reads `base.toml` once | P3.1 |
| 07 7.3: the sweep again, after 6.1 | P4.1 |
| I-50: identity apart, frozen | P2.5 |
| I-50: `test_imports` by package | P1.2 |
| I-50: the package moves | [Postponed](Postponed.md) |
| I-42 (round 07's postponed line): `_pages` and `load_across` stages named; the near-duplicate loops | P2.3, P2.4 |
| I-21: `config.parse` split | P2.2 |
