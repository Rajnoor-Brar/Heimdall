---
id: live-code-health
summary: Each runner file holds one job: the large ones are cut into families of modules, identity sits apart, and the style files and the parser are read once.
affects: runner, identity
issue: I-50
---

# One job a file (live)

## Now holds

- **The families**, each a row of [the runner's page](../stable/internals/runner.md), grouped by the package of I-50 each will join:
  - `config/`: `config` (the reader, `parse` a stage per table), `config_model`, `config_chain`, `config_imports`, `config_check` (rank 1);
  - `plan/`: `sweep` with `sweep_sets` (1); `tools` with `tools_packages`, `tools_folders`, `tools_cards`, `tools_point`, `tools_argv`, `tools_check` (2); `identity` (2);
  - `run/`: `execute` with `execute_prelim`, `record` with `record_snapshot` (3); `runs` with `runs_recorder` (1); `watch` with `watch_reducer` (4);
  - `draw/`: `plot` with `plot_figures`, `plot_style`, `plot_data`, `plot_checks`, `plot_pages`, and `overlay`; `report` with `report_sources`, `report_plan`, `report_place`, `report_tex`, `report_html` (4);
  - `session/`: `session` with `session_plan`, `session_jobs`, `session_signals`, `session_queue` (5);
  - `cli/`: `cli` with `cli_parse`, `cli_plot`, `cli_runs`, `cli_house`; `house` with `house_render`, `house_explain`, `house_status`, `house_clean` (5).
- **`identity.py`** (rank 2) holds what a point's identity and its seeds hash, apart from `record.py` and frozen: a change is ask-first ([invariants](../rules/invariants.md)).
- **One job a file** ([code](../rules/code.md)): over 800 lines, a file's docstring opens "One job:", or it is in `tests/runner/test_sizes.py`'s `LEFT` with its reason (`plot/figures/bars.py`, a plugin loaded by its path).
- **The rank check reads modules by their dotted name** (`tests/runner/test_imports.py`), so a subpackage's modules are ranked when I-50 makes them.
- **`_main` calls `HANDLERS[args.command]`**; the parser binds no handler ([the command line's shape](cli-shape.md)).
- **Read once:** a style file is parsed once a text, and the [heimdall] options are built once a process ([the schema walk](schema-walk.md)).

## No longer holds

- A function at its old module. Each name a cut moved is named at its new one, in docs and comments: `record.identity_parts` is `identity.identity_parts`, `session.build_plans` is `session_plan.build_plans`, `house.runs_listing` is `house_status.runs_listing`, `cli.parser` is `cli_parse.parser`, and so for each family.
- `config_check.check_stats` and `check_ranking` (nothing checked those tables alone), `plotdoc.from_in`, `jobqueue.place_last` and `measure.own_stats`: unused, gone.

## Decisions

- **V431** A moved name is imported from the module that owns it: no module re-exports another's names for its callers, and a test patches a name where the code looks it up. `statstable` keeps its re-export of `stats.table`: the runner reads the statistics table through it (`rankcmd`, `measure`, `report_place`, `plot`).
- **V432** A file cut into several is one family: one row of the runner's page names every module, and each module's docstring opens on its own part.
- **V433** A file read once a process is keyed by its text, not its mtime: an mtime ticks every few ms, so two writes can share one.

## Stable pages need

- None left naming a moved function at its old module: each was re-pointed in the commit that moved it (`runner`, `identity`, `provenance`, `plot-stage`, `run-flow`, `runs-listing`, `live-runs`, `caches`, `data-model`, `extending`, `tool-contract`, `reports`, `testing`).
- [runner](../stable/internals/runner.md): the cut rule and the families are written there; when crystallised, this page's decisions join it.
