---
id: runner
summary: the runner's modules and ranks, what each owns, what plugins may import; the C++ files and what each links
code: framework/runner/__init__.py, framework/runner, src
---

# The runner

One flat package, `framework/runner/`, with a declared rank per module. A module imports only from its own rank or a lower one, and the graph has no cycles. `RANKS` in `runner/__init__.py` is the one table: `tests/runner/test_imports.py` enforces it, and a test holds the table below to it. v1's lesson: the half whose layering was written down and checked held; the half that was not had nine cycles.

| Rank | Module | Owns |
|---|---|---|
| 0 | `errors.py` | `HeimdallError(message, where, hint)`, `did_you_mean` |
| 0 | `cards.py` | a tool's card as entries: parsed by its folder's `[card]` grammar, its sources merged, the final config written in its `[card] order` (`free`, `sequential`), the sidecar, YAML trees: [tool-contract](tool-contract.md) |
| 0 | `paths.py` | the two roots: Heimdall (`heimdall_root`, where the code is) and the work dir (`work_root`: `$HEIMDALL_WORK` or the walk up to a `heimdall.toml`), `heimdall.toml` read (`work_meta`) |
| 0 | `schema.py` | the errand file's schema, `framework/schema/run.toml`: every key's type, choices, bounds, default, inheritance, doc and notes |
| 0 | `hepfiles.py` | reading YODA text (1D and 2D objects, `/RAW` twins, counters; `.gz` too) and Rivet's data directories, once |
| 0 | `palettes.py` | framework/plot/palettes.toml read once: the curves' palettes, the grid's, the report's colours, the terminal's styles; a colour checked by its key |
| 0 | `plugins.py` | loading a folder's Python by path, once: `render.py`, `backend.py`, `provider.py`, the figures' plugins |
| 0 | `viewer.py` | the viewer: a page of blocks of labelled panels, sizes and columns, ← →, with a front block (a report's sources, V208) and blocks of text (`body`: a report's tools' configurations, V210) |
| 0 | `image.py` | Apptainer images: the system's runtime (`apptainer`, else `singularity`), an image by name in Himinbjorg's `images/` or by path, `heimdall image build` (heimdall.def filled, a clean copy of the checkout, `--fakeroot`) and the listing, the image a point runs in for provenance |
| 0 | `shellrc.py` | the block Heimdall keeps in ~/.bashrc and ~/.zshrc: `gjallarhorn [title]` and `bifrost`, between marker lines |
| 1 | `config.py` | load the errand file as written (`[file].import`, `-D`, vars) and `parse` it, a reader per table (`[errand]`, `[quantities]`, `[tools]`, each configuration through its layers), into the model |
| 1 | `config_model.py` | the model (`Tool`, `Quantity`, `Configuration`, `Errand`) and the tables' readers: `[cfgs]`, `[quantities]` rows, `to`, compound quantities, an events list as one configuration per count; `check_mark` |
| 1 | `config_chain.py` | a configuration's layers (`extends`), its chain and groups, its sweeps, what its chain's `[prelim]` infers, `apply_sets` |
| 1 | `config_imports.py` | the file read, presets, `[file].import` and the folders' imports, vars, the file's own text kept (`_own_of`), a Run's and an Errand's folder names (`run_name`, `errand_folder`) |
| 1 | `config_check.py` | the checks across keys: `[plot]`, `[stats]`, `[ranking]`, `[report]`, `[cluster]`, `[file.meta]`, the figure rules |
| 1 | `request.py` | `RunRequest`: what `heimdall run` was asked, read once from the parsed command line (`RunRequest.of`), frozen; the run path reads it, not `args` |
| 1 | `quantities.py` | the master TOML, static values and selectors, who consumes what (C7), provider checks (C10) |
| 1 | `sweep.py` | points from `vary` (grid, zip and listed rows: `Listed`, V154), point names, pages (`split_axes`: a listed group's paged members), a group's key, tag and labels at a point (`group_key`, `group_tag`, `group_labels`), `--points` |
| 1 | `labels.py` | Rivet `.plot` keys, YODA's text macros, line breaks, LaTeX → TLatex for Paint, TLatex → LaTeX for a label written in TLatex |
| 1 | `events.py` | the event stream: the bus, the watch socket (`Hub`), the `--journal` file, the run's own log (`RunLog`, V202) |
| 1 | `workdirs.py` | the work dirs this machine knows, by title: `<Himinbjorg>/workdirs.toml` (`$HEIMDALL_WORKDIRS`) |
| 1 | `runs.py` | the run registry, `<Himinbjorg>/runs/` (`$HEIMDALL_RUNS`): an entry per run and cluster submission, written whole by one writer |
| 1 | `progress.py` | a stage's steps and their counts: the `Reporter` the plot stage, its statistics and the report say through, each step a `step` event ([events](events.md)) |
| 1 | `derived.py` | derived axes, `[plot.derived]`: a plot-time quantity cut from another's list values ([plots-sets](../guide/plots-sets.md)) |
| 1 | `knowledge.py` | the docs as data: pages and frontmatter, the map, the drift report, the site |
| 2 | `tools.py` | the tool folders |
| 3 | `execute.py` | `[prelim]`, prepare steps, groups as supervised process groups, the count checks, settling products |
| 3 | `status.py` | the status and output pipes, read on a thread per tool; the filter rules; each tool's digest |
| 3 | `record.py` | identity, seeds, skip, provenance, `points.json` |
| 3 | `library.py` | the points library: `records|results/<A>/library/<key16>/`, its key (a hash of the identity parts less the card comments), `list`, `verify`, `prune`, `adopt`, and the lookups a run makes: [identity](identity.md) |
| 3 | `jobqueue.py` | the job queue's rules: a queued run's worker waiting its turn (`wait_turn`), the asks another process writes to it (`ask_dispatch`, `ask_cancel`): [run-queue](run-queue.md) |
| 3 | `serials.py` | a Run's baseline and which Run a run goes into: `choose`, `approve`, the serial question ([run-flow](run-flow.md)) |
| 3 | `results.py` | a run's results from Python, read from `points.json` |
| 4 | `watch.py` | the reducer of events (`State`), the live and plain views, `heimdall watch` |
| 4 | `plot.py` | the plot stage's drawing: metric pages, painting (Paint, other backends), the indexes, `plot --plan` |
| 4 | `plot_figures.py` | `Page`, `Figure`, an errand's figures (`figures`, `by_class`), the backends |
| 4 | `plot_style.py` | a page's style: base.toml, the house styles, the style file, the look keys; palettes, fills, titles |
| 4 | `plot_data.py` | the points' objects, the merged ROOT file, reference data, the members, the failure logs |
| 4 | `plot_checks.py` | `validate`, the figure checks, a page's texts and settings, the curves' looks and labels |
| 4 | `plot_pages.py` | the pages: a figure's cells and objects, the compared and derived pages, the merged curves |
| 4 | `overlay.py` | `heimdall overlay`: YODA and ROOT files drawn together, with no Run |
| 4 | `measure.py` | the stats stage: the pages a plot document defines read by Paint for their numbers (`--ranges-only`), each set's statistics table, bar graphs and summary, then the metric figures; it imports `plot`, and `plot` never imports it |
| 4 | `plotdoc.py` | a run's plot document, `results/<A>/<E>/<R>/plot.toml`: written by the run (what it knows rewritten, the user's `[plot]` and `[stats]` kept), read by every drawing as a `Doc`, a `DocConfiguration` and members |
| 4 | `statstable.py` | the statistics table: a page's numbers as rows, a set's `statistics.csv` written and read back (`read`), its bar graphs and summary (`write_set`, through `figures/bars.py`) |
| 4 | `rankcmd.py` | `heimdall rank`: a measured table's leaderboard, marginals and baseline, drawing nothing ([ranking](../guide/ranking.md)) |
| 4 | `post.py` | the pre, combined and post stages |
| 4 | `report.py` | `heimdall report`'s build: the plan placed, typeset and written, and what a source has not drawn drawn for the report (`_draw_for`, V211) |
| 4 | `report_sources.py` | a report's sources (result folders with a `plot.toml`, by address, run, path or glob) and their facts; recipes (`[report]`, `schema/report.toml`, V209); what each tool was given, from the records (`configured`, V210) |
| 4 | `report_plan.py` | a recipe and its sources resolved into a `Plan` of sections, built where `results/` has its sources (`_out`): grids of figures and statistics parts; `listing`, `starter` |
| 4 | `report_place.py` | a `Plan` placed: figures, parts and tables copied or drawn into the report's folder, stamped, laid out |
| 4 | `report_tex.py` | a placed report as LaTeX |
| 4 | `report_html.py` | a placed report as HTML |
| 4 | `cluster.py` | `heimdall cluster`: [cluster] in its layers, the Slurm scripts (a pre job, a points array, a finish job, each a `heimdall run --stages …`), `sbatch` and the dependencies, `jobs.toml`, `--status` (`sacct`, `squeue`), `--cancel` |
| 5 | `cli.py` | `argparse`: the parser, `RunRequest.of`, each command's handler, and printing; a run's handler hands its request to `session` |
| 5 | `session.py` | the run's orchestration, from a `RunRequest`: `build_plans`, the refusals, `run_command` (`run_one`), a worker of its own (`background`, `follow_worker`), the queue (`queue_run`, `queue_sweep`); never imports `cli` |
| 5 | `stages.py` | a job's seven stages as units: each an adapter giving one `Outcome`, walked in order by `run_stages`; the Run's snapshot and manifest, its listeners, and the plot stage's drawing under its lock (rank 5: the lock reads `house`; never imports `cli`) |
| 5 | `configure.py` | a run's configuration, then its acceptance (`commit`): each Run's config/ and registry entry written before any worker ([run-flow](run-flow.md)) |
| 5 | `complete.py` | `heimdall __complete`: TAB's candidates for a command, option or argument, from the parser it is handed (it never imports `cli`) |
| 5 | `diffcmd.py` | `heimdall diff`: two Runs of one Errand from their records, read only |
| 5 | `house.py` | `ls`, `explain`, `status`, `clean` |
| 5 | `docs.py` | `heimdall build --framework docs`: the generated pages (`docs/reference/`, `docs/client/CONTEXT.md`, `docs/MAP.md`) from the schema, base.toml, settings.toml, the tool folders and the CLI |
| 5 | `doctor.py` | `heimdall stack doctor`: every installed package's checks (its recipe's `[[verify]]`, through `recipes/verify.py`), the scan for libraries that no longer resolve, Heimdall's own rows |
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
