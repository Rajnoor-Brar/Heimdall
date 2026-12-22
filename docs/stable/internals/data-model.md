---
id: data-model
summary: the runner's types, which module owns each, and what each holds
code: framework/core/errand/config.py, framework/core/tools/tools_point.py, framework/core/primitives/spec.py, framework/core/errand/sweep.py, framework/plots/plot.py, framework/plots/plotdoc.py
---

# The data model

| Type | Module | Holds |
|---|---|---|
| `Errand` | `config` | the parsed errand file, in its own names: `path`, `assignment`, `name`, `serial`, `configuration` (`[errand].configuration`), `configurations`, `prelim`, `fixed`, `tools`, `quantities`, `plot`, `master_toml`, `raw` (the file's tables after imports, vars and `-D`), `sweep_runs`, `sweep_list`, `sets`, `included`, `imported`, `meta`, `families` (an events list's configurations), `stats`, `report`; `pick(name)` finds a configuration, else the file's |
| `Configuration` | `config` | one configuration: `key`, `folder`, `run_folder`, `serial`, `title`, `description`, `events`, `threads`, `parallelism`, `vary` (its `points` compiled to axes or one listed sum), `plot_points`, `combine`, `chain`, `pre`, `post`, `fixed`, `seed` (as written; `config_model.seed_parts` gives a plan's two words), `generate_cards`, `cluster`, `mark`, `serial_auto`, `serial_mode`, `origins` (where each value came from, in the file's names) |
| `Tool`, `Quantity` | `config` | a table each, with slots as the two above; a tool's `uses`, `card`, `output`, and its folder-specific keys in `Tool.extra`; a quantity's `values`, `tags`, `labels`, `styles`, `shape`, `exclude`, and `derived_from` for a derived axis (plot-time only) |
| `Point` | `sweep` | `index` (1-based; −1 pre, 0 post), `name`, `choice` (quantity → value index), `page`, `stage` |
| `Mapping` | `quantities` | how one quantity reaches one tool: `tag`, `form` (`key`, `keys`, `flag`, `option`, `config`, `seed`), `key`, `format`, `analysis`, `check` |
| `Override` | `quantities` | `(key, value, origin)`: what a `render.py` receives |
| `Folder` | `tools_packages` | a tool folder: `name`, `dir`, `spec` (its `tool.toml`), `origin` (`work`, `machine`, `shipped`), `chain` (it, then what it extends) |
| `Interface` | `tools_point` | `name`, `path`, `kind` (`fifo`, `file`, `product`, `pre`, `points`), `producer`, `readers`, `group`, `shard`; `paths` and `names` for `points` |
| `Step` | `tools_point` | one tool of one point: folder, group, exe, argv, env, cwd, log, status mode, filters, inputs, outputs, products, sidecar, count check, card lines and paths, config, prepare entry, `identity_parts`, `texts` |
| `PointPlan` | `tools_point` | one point or stage: `point`, `values`, `out`, `res`, `groups`, `rendered`, `context_tools`, `interfaces`, `consumers`, `identity`, `seed`, `writes`, `context`, `upstream`, `deal`, `card_checked` (its cards read in configuration; else at its start), `changed` (why a configured point is not run) |
| `Task`, `Graph` | `graph` | one task of a launch: its name, stage, place, cores, priority and what it needs; all of them with the Run's point rows ([run-queue](run-queue.md)) |
| `TaskSpec`, `Outcome` | `primitives.spec` | what a worker is told to do; what it answers: verdict, cause, message, each tool's exit, seconds, warnings and counts |
| `Message` and its kinds | `execution.wire` | what the staff say to each other: `Want`, `Assign`, `Commit`, `Cancel`, the beats, … |
| `OverseerState`, `ForemanState` | `logging.state` | the staff's state as published in `.state` files |
| `RunView` | `watcher.view` | one Run as every view shows it, read from those files ([views](views.md)) |
| `Stream`, `Capture` | `logging.stream`, `logging.capture` | one log file's writer; a tool's output read into records, counts and its outcome ([events](events.md)) |
| `RunRequest` | `request` | what `heimdall run` was asked: file, configuration, `-D`, points, stages, `--rerun`, … |
| `Run` | `initiator` | what a launch made: its Run, uuid, attempt and task numbers |
| `Reporter` | `progress` | a stage's steps, as `step` events or lines |
| `Figure` | `plot` | one `[plot.figures.<key>]`: `kind`, `type`, `name`, `objects`, `labels`, `table`, `weight` (its pages' weight in a point's loss), and each class's own (`view` and `stats` for a view figure) |
| `Compared` | `plot` | one configuration of a compare figure |
| `Page` | `plot` | one page: name (`<set>/<batch>/<object>`), config path, output, `batch`, object, document, sources, variants, data, overrides, ranges, the engine's numbers, merged style, `overlay`, `bands`, `metric`, `set`, `rel`, `root`, `numbers` (its stat set's folder), `merged`, `runs` |
| `StatSet`, `Lens` | `stats.spec`, `stats.lens` | a stat set as declared: `where`, `objects` and their weights, `groups`, `lens`, `coverage`, `within`, …; how a curve is looked at before it is measured ([plots-statistics](../guide/plots-statistics.md)) |
| `Obs`, `PointLoss`, `Ranking` | `stats.chain`, `stats.ranking` | one (point, observable) row as the chain reads it, with its `stratum`; a point's loss and its record; a set ranked, its `strata` |
| `Doc`, `DocConfiguration` | `plotdoc` | a run and its configuration as a drawing reads them from `plot.toml` |
