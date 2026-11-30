---
id: runner
summary: the runner's modules and ranks, what each owns, what plugins may import; the C++ files and what each links
code: framework/runner/__init__.py, framework/runner, src
---

# The runner

One flat package, `framework/runner/`, with a declared rank per module. A module imports only from its own rank or a lower one, and the graph has no cycles. `RANKS` in `runner/__init__.py` is the one table: `tests/runner/test_imports.py` enforces it, by dotted name (a subpackage's too), and holds the table below to it. A name is imported from the module that owns it: no module re-exports another's, but `statstable`, the runner's reader of `stats.table`. v1's lesson: the half whose layering was checked held; the other had nine cycles.

A file that held several jobs is cut into a family of modules, one job each: its row names them all, and each module's docstring opens on its own part. A file over 800 lines opens "One job:" and names it, or is in `LEFT` with its reason (`tests/runner/test_sizes.py`).

| Rank | Module | Owns |
|---|---|---|
| 0 | `errors.py` | `HeimdallError(message, where, hint)`, `did_you_mean` |
| 0 | `cards.py` | a tool's card as entries: parsed by its folder's `[card]` grammar, its sources merged, the final config written in its `[card] order` (`free`, `sequential`), the sidecar, YAML trees: [tool-contract](tool-contract.md) |
| 0 | `paths.py` | the two roots: Heimdall (`heimdall_root`, where the code is) and the work dir (`work_root`: `$HEIMDALL_WORK` or the walk up to a `heimdall.toml`), `heimdall.toml` read (`work_meta`) |
| 0 | `schema.py` | the errand file's schema, `framework/schema/run.toml`: each key's type, choices, bounds, default, inheritance, doc and notes; its `[tree]`, where each table of an errand file and a plot document sits, checked in one pass by `schema.walk` (a table at no place refused where written; a tool table's unknown keys are its folder's options); the figure classes' rules (`framework/schema/figure_classes.toml`, `schema.figure_classes`) |
| 0 | `hepfiles.py` | reading YODA text (1D and 2D objects, `/RAW` twins, counters; `.gz` too) and Rivet's data directories, once |
| 0 | `palettes.py` | framework/plot/palettes.toml read once: the curves' palettes, the grid's, the report's colours, the terminal's styles; a colour checked by its key |
| 0 | `plugins.py` | loading a folder's Python by path, once: `render.py`, `backend.py`, `provider.py`, the figures' plugins |
| 0 | `viewer.py` | the viewer: a page of blocks of labelled panels, sizes and columns, ← →, with a front block (a report's sources, V208) and blocks of text (`body`: a report's tools' configurations, V210) |
| 0 | `image.py` | Apptainer images: the system's runtime (`apptainer`, else `singularity`), an image by name in Himinbjorg's `images/` or by path, `heimdall image build` (heimdall.def filled, a clean copy of the checkout, `--fakeroot`) and the listing, the image a point runs in for provenance |
| 0 | `shellrc.py` | the block Heimdall keeps in ~/.bashrc and ~/.zshrc: `gjallarhorn [title]` and `bifrost`, between marker lines |
| 1 | `config.py`, `config_model.py`, `config_chain.py`, `config_imports.py`, `config_check.py` | the errand file loaded as written (`[file].import`, `-D`, vars, presets) and parsed, a reader per table, into the model (`Tool`, `Quantity`, `Configuration`, `Errand`); a configuration's layers and chain; the checks across keys |
| 1 | `request.py` | `RunRequest`: what `heimdall run` was asked, read once from the parsed command line (`RunRequest.of`), frozen; the run path reads it, not `args` |
| 1 | `quantities.py` | the master TOML, fixed values and selectors, who consumes what (C7), provider checks (C10) |
| 1 | `values.py`, `sweep.py`, `sweep_sets.py` | value specs and bundles (`values`); points from `vary` (grid, zip and listed rows: `Listed`, V154), point names, pages (`split_axes`: a listed group's paged members), a group's key, tag and labels at a point, `--points`; the page sets (`set_entries`, `set_cells`) |
| 1 | `labels.py` | Rivet `.plot` keys, YODA's text macros, line breaks, LaTeX → TLatex for Paint, TLatex → LaTeX for a label written in TLatex |
| 1 | `events.py` | the event stream: the bus, the watch socket (`Hub`), the `--journal` file, the run's own log (`RunLog`, V202) |
| 1 | `workdirs.py` | the work dirs this machine knows, by title: `<Himinbjorg>/workdirs.toml` (`$HEIMDALL_WORKDIRS`) |
| 1 | `runs.py`, `runs_recorder.py` | the run registry, `<Himinbjorg>/runs/` (`$HEIMDALL_RUNS`): an entry per run and cluster submission, written whole by one writer (`Recorder`) |
| 1 | `progress.py` | a stage's steps and their counts: the `Reporter` the plot stage, its statistics and the report say through, each step a `step` event ([events](events.md)) |
| 1 | `derived.py` | derived axes, `[plot.derived]`: a plot-time quantity cut from another's list values ([plots-sets](../guide/plots-sets.md)) |
| 1 | `knowledge.py` | the docs as data: pages and frontmatter, the map, the drift report, the site |
| 2 | `tools.py`, `tools_packages.py`, `tools_folders.py`, `tools_cards.py`, `tools_point.py`, `tools_argv.py`, `tools_check.py` | the tool folders ([tool-contract](tool-contract.md)) and their packages, a card's values, a point's plan (`PointPlan`, `plan_point`) and its folders, a step's argv, the cards checked |
| 2 | `identity.py` | what an identity and a seed hash: frozen ([identity](identity.md)) |
| 3 | `execute.py`, `execute_prelim.py` | `[prelim]`, prepare steps, groups as supervised process groups, the count checks, settling products |
| 3 | `status.py` | the status and output pipes, read on a thread per tool; the filter rules; each tool's digest |
| 3 | `record.py`, `record_snapshot.py` | seeds assigned, skip, `--why`, provenance, `points.json`; a Run's snapshot, given cards and marks |
| 3 | `library.py` | the points library: `records|results/<A>/library/<key16>/`, its key (the identity parts less the card comments), `list`, `verify`, `prune`, `adopt`, a run's lookups: [identity](identity.md) |
| 3 | `jobqueue.py` | the job queue's rules: a queued run's worker waiting its turn (`wait_turn`), the asks another process writes to it (`ask_dispatch`, `ask_cancel`): [run-queue](run-queue.md) |
| 3 | `serials.py` | a Run's baseline and which Run a run goes into: `choose`, `approve`, the serial question ([run-flow](run-flow.md)) |
| 3 | `results.py` | a run's results from Python, read from `points.json` |
| 4 | `watch.py`, `watch_reducer.py` | the reducer of events (`State`), the live and plain views, `heimdall watch` |
| 4 | `plot.py`, `plot_figures.py`, `plot_style.py`, `plot_data.py`, `plot_checks.py`, `plot_pages.py`, `overlay.py` | the plot stage: the figures, a page's style layers, the points' objects and the merged ROOT file, the figure checks, the pages, the drawing (Paint and the other backends); `heimdall overlay` on files |
| 4 | `measure.py` | the stats stage: the pages read by Paint for their metrics (`--ranges-only`), each set's statistics table, bar graphs and summary, then the metric figures; it imports `plot`, and `plot` never imports it |
| 4 | `plotdoc.py` | a run's plot document, `results/<A>/<E>/<R>/plot.toml`: written by the run (the user's `[plot]` and `[stats]` kept), read by every drawing as a `Doc`, a `DocConfiguration` and members |
| 4 | `statstable.py` | the statistics table: a page's numbers as rows, a set's `statistics.csv` written and read back (`read`), its bar graphs and summary (`write_set`, through `figures/bars.py`) |
| 4 | `rankcmd.py` | `heimdall rank`: a measured table's leaderboard, marginals and baseline, drawing nothing ([ranking](../guide/ranking.md)) |
| 4 | `post.py` | the pre, combined and post stages |
| 4 | `report.py`, `report_sources.py`, `report_plan.py`, `report_place.py`, `report_tex.py`, `report_html.py` | `heimdall report`: its sources and recipes (`[report]`, `schema/report.toml`, V209), the `Plan` they resolve to, placed, typeset as LaTeX and HTML, and what a source has not drawn drawn for it (V211) |
| 4 | `cluster.py` | `heimdall cluster`: [cluster] in its layers, the Slurm scripts (a pre job, a points array, a finish job, each a `heimdall run --stages …`), `sbatch` and the dependencies, `jobs.toml`, `--status` (`sacct`, `squeue`), `--cancel` |
| 5 | `cli.py`, `cli_parse.py`, `cli_plot.py`, `cli_runs.py`, `cli_house.py` | `argparse`: the parser (binding no handler), `RunRequest.of`, each command's handler by its name (`HANDLERS`: the drawing commands, a job's, the house commands'), and printing; a run's handler hands its request to `session` |
| 5 | `session.py`, `session_plan.py`, `session_jobs.py`, `session_signals.py`, `session_queue.py` | a run from a `RunRequest`: plan and refusals (`build_plans`), `run_command` (`run_one`), signals, its worker (`background`, `follow_worker`), the queue (`queue_run`, `queue_sweep`) and its commands; never imports `cli` |
| 5 | `stages.py` | a job's seven stages as units: each an adapter giving one `Outcome`, walked in order by `run_stages`; the Run's snapshot and manifest, its listeners, and the plot stage's drawing under its lock (the lock reads `house_status`; never imports `cli`) |
| 5 | `configure.py` | a run's configuration, then its acceptance (`commit`): each Run's config/ and registry entry written before any worker ([run-flow](run-flow.md)) |
| 5 | `complete.py` | `heimdall __complete`: TAB's candidates for a command, option or argument, from the parser it is handed (it never imports `cli`) |
| 5 | `diffcmd.py` | `heimdall diff`: two Runs of one Errand from their records, read only |
| 5 | `house.py`, `house_render.py`, `house_explain.py`, `house_status.py`, `house_clean.py` | `ls`; the terminal's colours; `explain`; what a Run is and was (`status`, `runs`' listing, `show`, `log`, `mark`'s lines); `clean` |
| 5 | `docs.py` | `heimdall build --framework docs`: the generated pages (`docs/reference/`, `docs/client/CONTEXT.md`, `docs/MAP.md`) from the schema, base.toml, settings.toml, the tool folders and the CLI |
| 5 | `doctor.py` | `heimdall stack doctor`: each installed package's recipe `[[verify]]` (through `recipes/verify.py`), the scan for libraries no longer resolving, Heimdall's own rows |
| 5 | `bifrost.py` | `bifrost` (also `heimdall bifrost`): the environment's packages, conda-forge's (`base_packages`) and PyPI's (`base_pypi`) |
| 5 | `setup.py` | `heimdall setup` (a work dir from `framework/templates/work/`, never overwriting) and `heimdall where`; the `[framework] expects` warning |

## Plugins and dependencies

- A tool plugin (`render.py`, `provider.py`) and a backend's `backend.py` may import only `PLUGINS_MAY_IMPORT`, and never another plugin. The figures' plugins import nothing of the runner.
- The runner is standard library plus `tomli_w`. Lazily: `yaml` (Sherpa's plugin), `uproot` (the Delphes count, `heimdall overlay` on ROOT files), YODA's Python (figures, backends), PIL (sheets). `rich` is optional.

## The C++

No libraries and no namespace hierarchy: a few headers, and apps that each link what their `// requires:` line names ([cxx-kits](cxx-kits.md)).

| File | Is | Links |
|---|---|---|
| `Status.hh` | `Status::Reporter`: JSON lines to `$HEIMDALL_STATUS_FD`, or plain stderr; heartbeat; drop-on-full | nothing |
| `Kit.hh` | `Kit::Exit` (the exit-code table), `Kit::Args`, `Kit::Json` | nothing |
| `Module.hh` | the kit for module programs: argv, config, HepMC input, ΣW, σ, `RootOut`, the report | HepMC3, toml++, (ROOT) |
| `PythiaRun.hh` | App_Pythia's Pythia rules, shared with integrated programs: σ combination, stamping, seed check, chunking | Pythia 8, HepMC3 |
| `App_Pythia.cc` | Pythia → HepMC3, threaded, σ combined, sidecar | Pythia 8, HepMC3, zstd, zlib |
| `App_PythiaCheck.cc` | the card check: Pythia's own reader on every line | Pythia 8 |
| `App_yd2rt.cc` | YODA → ROOT; `--merge` | YODA, ROOT |
| `Apps/Paint/` | pages from page TOMLs and the style, many per process | ROOT, toml++ |
