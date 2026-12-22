---
id: data-model
summary: the runner's types, which module owns each, and what each holds
code: framework/core/errand/config.py, framework/core/tools/tools.py, framework/core/errand/sweep.py, framework/plots/plot.py, framework/plots/plotdoc.py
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
| `Folder` | `tools` | a tool folder: `name`, `dir`, `spec` (its `tool.toml`), `origin` (`work`, `machine`, `shipped`), `chain` (it, then what it extends) |
| `Interface` | `tools` | `name`, `path`, `kind` (`fifo`, `file`, `product`, `pre`, `points`), `producer`, `readers`, `group`, `shard`; `paths` and `names` for `points` |
| `Step` | `tools` | one tool of one point: folder, group, exe, argv, env, cwd, log, status mode, filters, inputs, outputs, products, sidecar, count check, card lines and paths, config, prepare entry, `identity_parts`, `texts` |
| `PointPlan` | `tools` | one point or stage: `point`, `values`, `out`, `res`, `groups`, `rendered`, `context_tools`, `interfaces`, `consumers`, `identity`, `seed`, `writes`, `context`, `upstream`, `deal`, `card_checked` (its cards read in configuration; else at its start), `changed` (why a configured point is not run) |
| `ToolState`, `Reader` | `status` | what views show per tool; one process's status and output pipes, on a thread |
| `Bus`, `RunBus`, `Hub`, `Journal`, `RunLog` | `events` | the event stream; a run's view of it in a sweep; the watch socket; `status.jsonl`; a job's `events.jsonl` |
| `State`, `PlainView`, `LiveView` | `watch` | the reducer of events, and the views that render it |
| `ToolResult`, `PointResult`, `Stopper`, `Budget` | `execute` | exits, causes (`prelim`, `card` and `changed` blame no tool), messages; the stop and pause flags; the cores runs share |
| `Configured` | `configure` | one configuration as configured: its plans, its Run, the serial question's answer |
| `RunEntry`, `RunState` | `runs` | a registry entry as read, and its state ([live runs](live-runs.md)) |
| `Reporter` | `progress` | a stage's steps, as `step` events or lines |
| `Figure` | `plot` | one `[plot.figures.<key>]`: `kind`, `type`, `name`, `objects`, `labels`, `table`, `weight` (its pages' weight in a point's loss), and each class's own (`view` and `stats` for a view figure) |
| `Compared` | `plot` | one configuration of a compare figure |
| `Page` | `plot` | one page: name (`<set>/<batch>/<object>`), config path, output, `batch`, object, document, sources, variants, data, overrides, ranges, the engine's numbers, merged style, `overlay`, `bands`, `metric`, `set`, `rel`, `root`, `numbers` (its stat set's folder), `merged`, `runs` |
| `StatSet`, `Lens` | `stats.spec`, `stats.lens` | a stat set as declared: `where`, `objects` and their weights, `groups`, `lens`, `coverage`, `within`, …; how a curve is looked at before it is measured ([plots-statistics](../guide/plots-statistics.md)) |
| `Obs`, `PointLoss`, `Ranking` | `stats.chain`, `stats.ranking` | one (point, observable) row as the chain reads it, with its `stratum`; a point's loss and its record; a set ranked, its `strata` |
| `Doc`, `DocConfiguration` | `plotdoc` | a run and its configuration as a drawing reads them from `plot.toml` |
