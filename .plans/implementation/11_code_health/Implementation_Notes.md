# Round 11: implementation notes

## 2026-11-29, P1.1, every file over 800 lines, and its cuts

Measured at `65c84b8` (round 10's close): `find framework -name '*.py' | xargs wc -l | awk '$1>800'`. Sixteen files, where the plan's `fc70439` had fifteen: `migrate.py` is gone (round 03), and `session.py` (round 05) and `plot/mpl/backend.py` (round 08) are new.

The tools, in `$HEIMDALL/forge/scratch/11/`:
- `calls.py FILE [NAME…]`: the call graph of rule 1, over top-level names. A function's own locals (its arguments and what it assigns) never name a module's, and a string counts only in an annotation;
- `layer.py FILE MOD:RANGES … MOD:* [@NAME=MOD]`: the names split by line ranges into ordered modules (`*` takes the rest), then each name a lower module needs pulled down into it until none needs a higher one (rules 1 to 3). It prints each module's lines;
- `pulls.py`: the same split, printing each upward use before the pull, which is how each order below was chosen;
- `move.py SOURCE TARGET NAME… --doc …`: the move itself (P2), with the callers re-pointed (rule 5);
- `sizes.py`: P1.1's check.

The modules are listed lowest first: each imports only those before it. Lines are the moved statements', without the new heads.

| File | Lines | The cut |
|---|---|---|
| `runner/report.py` | 2,476 | `report_sources` 379, `report_plan` 766, `report_place` 499, `report_tex` 215, `report_html` 94; `report` keeps `build`, `_draw_for` and the drawing for the report, 143. `report_plan` takes `chosen`, `_fell`, `_fell_lines`, `drawings_root` and `_drawing_name` (rule 1: lower users). `report_plan` is about 900 with its head: "One job:" |
| `runner/plot.py` | 2,475 | `plot_figures` 116 (`Page`, `Figure`, `figures`, the backends, the constants), `plot_style` 296 (with `chosen`, which `titles_of` reads), `plot_data` 190, `plot_checks` 378 (`validate` with the figure checks, `page_settings`, the curve looks and labels, `endpoints`), `plot_pages` 570 (with `_metric_of` and `_heatmap`, which `_pages` calls); `plot` keeps the metric pages, painting and drawing, 499; `overlay` 99. Order: figures, style, data, checks, pages, plot, overlay |
| `runner/cli.py` | 2,435 | `cli_parse` (`parser`, `parse`, `_options`, the flags, the help texts), `cli_plot` (plot, stats, report, overlay, check and the documents), `cli_runs` (stop, runs, relaunch, resume, the prompt, watch), `cli_house` (status, clean, library, reproduce, log, show, mark); `cli` keeps `HANDLERS`, `_main` and the small commands. **Blocked as it stands:** `parser()` binds each subparser's handler from `HANDLERS` (`set_defaults(handler=…)`), so the parser needs every command, and `cmd_check` and `unparsed` need the parser: every cut is a cycle. The one change beyond a move, for rule 3: the parser binds no handler, and `_main` calls `HANDLERS[args.command]`. `test_one_cli.py:175` reads the table instead of `.handler` |
| `runner/config.py` | 1,945 | `config_model` 314 (the tables' readers, `check_mark`, `Tool`, `Quantity`, `Configuration`, `Errand`, with `DEFAULT_PRESETS`), `config_chain` 277 (layers, the chain, `apply_sets`), `config_imports` 428 (presets, imports, vars), `config_check` 290 (the checkers); `config` keeps `load`, `_load`, `parse` and the folder imports that call `_load` again (`_shared_folders`, `_folders`), 355. The plan kept the model in `config.py`; the chain needs it, so it goes down (rule 2) |
| `runner/tools.py` | 1,709 | `tools_packages` 111, `tools_folders` 165, `tools_cards` 122 (placeholders, native values), `tools_point` 179 (`Interface`, `Step`, `PointPlan`, `RunFolders`, the folders of a Run), `tools_argv` 390 (a card rendered, a tool's argv, `finalise`); `tools` keeps `plan_point` and the context, 383; `tools_check` 153 (the card checks and views) |
| `runner/session.py` | 1,414 | `session_plan` 295 (the plans, refusals, the printed plan, the stages and marks), `session_jobs` 133 (a registry entry acted on: cancel, forget, dispatch, prioritise), `session_signals` 84, `session_queue` 343 (queueing, a sweep, the background, following a worker); `session` keeps `run_command`, `_runs` and `run_one`, 376 |
| `runner/house.py` | 1,342 | `house_render` 40, `house_explain` 250, `house_status` 678, `house_clean` 98; `house` keeps `heimdall ls`, 84 |
| `stats/ranking.py` | 1,153 | **One job:** "statistics rows in, each point's loss and rank out". No cut holds: `Settings`, `Method` and `Ranking` name the marginals and the baseline, and `rank` every stage, so each stage module would import the types and the types it (`pulls.py`: 30 upward uses) |
| `plot/figures/bars.py` | 1,040 | `bars` 173, `bars_summary` 240, `bars_leaderboard` 449 |
| `runner/watch.py` | 1,004 | `watch_reducer` 301; `watch` keeps the screen, the views and following, 609 |
| `runner/plotdoc.py` | 1,001 | **One job:** "a plot document written and read: one Run's, and the Runs' together". `load` reads an across document with `load_across`, which loads each Run's with `load`: the across cut is a cycle. `load_across` is split into stages in place (P2.4) |
| `runner/record.py` | 996 | `identity` (P2.5); `record_snapshot` (a Run's snapshot, V158); `record` keeps skip-unchanged, provenance and the marks |
| `runner/sweep.py` | 988 | `sweep` 115 (points from `vary` and `plot_points`), `sweep_sets` 740 (the page sets, V159) |
| `plot/mpl/backend.py` | 946 | **One job:** "a page document drawn with matplotlib". Its functions are one page's parts, each read by `_page` or `_figure` |
| `runner/runs.py` | 922 | `runs_recorder` 213 (`Recorder`, `Tally`); `runs` keeps the registry, 545 |
| `runner/execute.py` | 907 | `execute_prelim` 131 (the count check, `[prelim]`); `execute` keeps a group and a point, 618 |

Ranks: each new module takes its file's rank; `identity` is 2, as the plan says. The rank test reads ranks only, so the chain order is the cycle test's to hold.

## 2026-11-29, P2.6, what changed from P1.1's table

- `plot/figures/bars.py` is not cut: it is `test_sizes.py`'s one `LEFT` entry. A plugin loaded by its path (`plugins.load`; statstable's `CODE_FILES` hash it for the drawing's identity) is one file to its loader, and its tests reach its private names through `bars.`.
- `record_snapshot` and `sweep_sets` sit above their old files, not below: each needs the old file's helpers (`record`'s `FORMAT`, `git_state`, `now`, `write_atomic`; `sweep`'s `Point`, `pages`, `split_axes`), and neither old file uses what moved. `runs_recorder` likewise imports `runs`.
- `sweep_sets` came out 858 lines, not 740 (the heads and the imports): its docstring opens "One job:".
- `cli`'s four modules are as P1.1 wrote, with `narrowed_by`, `_has_configurations` and `_record_config` in `cli_plot` (lower users, rule 1).
- Tools added: `ranks.py` (RANKS rewrapped by rank from its literal), `docnames.py` (a doc's or comment's `old.name` re-pointed, `--fix`), `fromcheck.py`, `undef.py`, `unused.py`, `check_groups.py`.

## 2026-11-29, P3 and P4

- P3's cache key is the file's text, not its `st_mtime_ns` (P3_caches' log): an mtime ticks every few ms.
- P4.1 kept the `stages.run_*` adapters (reached by name) and deleted five names (P4_sweep's log). One contradiction is left for the developer: `plot_style.chosen` and `schema.NATIVE` describe a v2 file's top-level `"default"` as native and a v3 file's as not, but no reader tells the two apart.
