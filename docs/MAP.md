# Map

Generated: `heimdall utils build --framework docs`. One line a page: what it holds, its size.
`⟵ live:` a live doc changes that page, and wins until crystallised (see `work`).

## rules

- [code](rules/code.md): how code here is written; rules that hold across modules and are not visible from one file (2 KB)
- [invariants](rules/invariants.md): what must never happen in this repo and on this machine, and why; read before acting (3 KB)
- [work](rules/work.md): where work in progress lives; the pipeline from audit or spec to a closed round; the live-doc format; the crystallise protocol (9 KB)
- [writing](rules/writing.md): how a page is written, where a fact belongs, how anything cites anything (3 KB)

## client

- [context](client/CONTEXT.md): what an AI working in a work dir needs first; heimdall utils context prints it (14 KB)

## reference

- [colormaps](reference/colormaps.md): every colour map heat.map, curves.colormap, [stats] landscape_map and [report] take, by source (2 KB)
- [commands](reference/commands.md): every heimdall command and its arguments (30 KB) ⟵ live: live-bars-end, live-plot-inputs, live-rank-reads, live-sources, live-stamps, live-working
- [keys](reference/keys.md): every setting in one line each, for grep: key, type, default (15 KB)

## reference/settings

- [settings-cluster](reference/settings/cluster.md): every key of [slurm] (once [cluster]), for running a job on Slurm (8 KB) ⟵ live: live-slurm-watch, live-sync
- [settings-errand](reference/settings/errand.md): every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect (32 KB)
- [settings-plot](reference/settings/plot.md): every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect (50 KB) ⟵ live: live-bars-end
- [settings-report](reference/settings/report.md): every key of a report's recipe: [report] and [[report.section]] (10 KB)
- [settings-stack](reference/settings/stack.md): every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them (7 KB)
- [settings-style](reference/settings/style.md): every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them (22 KB)
- [settings-tools](reference/settings/tools.md): every key of a [tools.<name>] table, and each standard tool's own options (6 KB)

## reference

- [stats-views](reference/views.md): every stats view: the question it answers, what it reads and draws, when and where it is drawn (5 KB) ⟵ live: live-bars-end

## stable/start

- [everyday](stable/start/everyday.md): the everyday commands and what to write for the common needs, on one page (5 KB) ⟵ live: live-command-groups, live-sites, live-slurm-watch
- [first-run](stable/start/first-run.md): a first run from a new work dir to drawn pages, what to look at, and how a job behaves on a terminal (4 KB) ⟵ live: live-bars-end
- [model](stable/start/model.md): what Heimdall is, how a run works, the core vocabulary, and the three places files live (5 KB) ⟵ live: live-bars-end

## stable/guide

- [chains](stable/guide/chains.md): chains of tools: file chains, other generators, comparing generators and setups, stages made once (5 KB) ⟵ live: live-chain-scopes, live-shards
- [errand-file](stable/guide/errand-file.md): an errand file's anatomy, a complete example, which value wins, imports and starting a new assignment (10 KB) ⟵ live: live-chain-scopes, live-looks, live-plot-inputs, live-plot-off, live-quantity-labels, live-shards-views, live-shards, live-stats-analyses, live-stats-chain, live-stats-forms, live-stats-sets, live-unused-quantities
- [guide-failures](stable/guide/failures.md): what to do when a point fails, and what each common refusal means (4 KB) ⟵ live: live-stats-forms
- [housekeeping](stable/guide/housekeeping.md): check, status, clean, reproduce, diff, and pinning which stack a study was made with (3 KB) ⟵ live: live-command-groups
- [outputs](stable/guide/outputs.md): what a run writes and where: records, results, reports, cache; what is kept; what may be deleted (8 KB) ⟵ live: live-plot-inputs
- [overlay](stable/guide/overlay.md): heimdall u-res overlay: any YODA or ROOT files on one page, with no errand file (1 KB) ⟵ live: live-plot-inputs, live-sources
- [paths](stable/guide/paths.md): how a path in an errand file resolves, how a Run's folder is named, and every placeholder (7 KB) ⟵ live: live-batch
- [plots-across](stable/guide/plots-across.md): the Runs of an errand on one page: [plot.across], @events, @mark, [from], prefer and ignore (4 KB) ⟵ live: live-stats-sets
- [plots-curves](stable/guide/plots-curves.md): curves' labels and looks, per quantity value, per tag across Runs, and bands (3 KB) ⟵ live: live-axes, live-canonical, live-fills, live-fits, live-legend, live-pads, live-sweep-colours
- [plots-data](stable/guide/plots-data.md): reference data on pages, why the map is explicit, and ratio pads (1 KB) ⟵ live: live-canonical, live-fits, live-sources
- [plots-figures](stable/guide/plots-figures.md): figure classes and what each builds, types, and how a figure inherits [plot] (6 KB) ⟵ live: live-plot-inputs, live-plot-numbers, live-stats-sets
- [plots-sets](stable/guide/plots-sets.md): pages of chosen points: the totality set, named sets with page axes and curve groups, where, a list of pages, derived axes, looks, short forms, split (10 KB) ⟵ live: live-batch, live-legend, live-plot-numbers, live-quantity-labels, live-shards-views
- [plots-statistics](stable/guide/plots-statistics.md): the numbers behind each page: when a set is measured, [stats], statistics.csv's columns and sidecar, the metrics, the bar graphs (8 KB) ⟵ live: live-bars-end, live-colormaps, live-drawing, live-landscape, live-looks, live-parallel-paths, live-plot-numbers, live-plot-off, live-scales, live-stamps, live-stats-analyses, live-stats-chain, live-stats-forms, live-stats-sets, live-stats-store, live-stratum, live-views
- [plots-style](stable/guide/plots-style.md): how a page's look is layered, a style file, legends outside the frame, and seeing the merged style (7 KB) ⟵ live: live-axes, live-canonical, live-colormaps, live-fills, live-legend, live-looks, live-mpl-native, live-pads, live-parallel-paths, live-plot-numbers, live-quantity-labels, live-scales, live-sweep-colours, live-views, live-working
- [plots-summary](stable/guide/plots-summary.md): a set's summary: summary.pdf typeset by pdflatex, summary.html, its sections and leaderboard, density, its words, and what happens without TeX (6 KB) ⟵ live: live-bars-end, live-colormaps, live-drawing, live-landscape, live-looks, live-mpl-native, live-stamps, live-stats-analyses, live-stats-chain, live-stats-sets, live-stats-speed, live-stratum, live-views
- [plots](stable/guide/plots.md): how a run's pages get made, and how to get the ones you want; objects, figures, pages and sets (10 KB) ⟵ live: live-batch, live-plot-inputs, live-plot-off, live-stats-sets
- [programs](stable/guide/programs.md): your own programs in a chain: a module, an integrated program, an exec tool, a tool folder of your own (4 KB) ⟵ live: live-chain-scopes
- [ranking](stable/guide/ranking.md): the Grand Ranking: how statistics.csv becomes each point's loss and rank; costs, gates, the leaderboard, marginals, baseline, the method record, heimdall u-res rank (11 KB) ⟵ live: live-landscape, live-metrics-more, live-plot-numbers, live-rank-reads, live-stats-analyses, live-stats-chain, live-stats-forms, live-stats-sets, live-stratum, live-views
- [reports](stable/guide/reports.md): heimdall u-res report: an A4 report of Runs' pages and numbers; recipes, sections, what it draws for itself, where it is built (8 KB) ⟵ live: live-bars-end, live-batch, live-drawing
- [results-python](stable/guide/results-python.md): reading a run's results from Python, for notebooks and statistics tools (1 KB)
- [scale](stable/guide/scale.md): making a study bigger: more Rivets, several points at once, replicas and combine, seeds, several event counts, Slurm (6 KB) ⟵ live: live-chain-scopes, live-cluster-hpc, live-concurrency, live-image-route, live-seeds-library, live-shards-views, live-shards, live-site-role, live-sites, live-slurm-watch, live-sync, live-twins
- [sweeps](stable/guide/sweeps.md): recipes for points: the points expression (products and sums), value specs and bundles, fixed values, native keys, analysis options, several configurations (6 KB) ⟵ live: live-batch, live-unused-quantities
- [validation](stable/guide/validation.md): every rule checked at plan time, C1–C14, with an example message (4 KB) ⟵ live: live-stats-forms
- [watching](stable/guide/watching.md): looking before running, subsets, reruns, following a job, and a Run's record as a config (6 KB) ⟵ live: live-plot-off, live-watch-eta

## stable/tools

- [tools-delphes](stable/tools/delphes.md): the delphes tool: it reads a file, never a FIFO; its card and count check (1 KB) ⟵ live: live-shards
- [tools-exec](stable/tools/exec.md): the exec tool: any executable; heimdallkit; turning a program into a tool folder of your own (1 KB)
- [tools-hadd](stable/tools/hadd.md): the hadd tool: ROOT's hadd, a merger; Delphes's shard handler and its copies' merge (1 KB)
- [tools-herwig](stable/tools/herwig.md): the herwig tool: read and run, beams in Herwig's slots, its four PDF objects, the repository (2 KB)
- [tools-madgraph](stable/tools/madgraph.md): the madgraph tool: proc card, launch script, the cached process directory, showering its LHE (1 KB)
- [tools-merge](stable/tools/merge.md): the merge tool: rivet-merge, in post; also what shards, combine and merged figures use (1 KB) ⟵ live: live-shards
- [tools-module](stable/tools/module.md): the module tool: running a Module.hh program; its config, counts and integrated programs (1 KB)
- [tools-overview](stable/tools/overview.md): the standard tools at a glance; tools, packages and libraries; what is not a tool (4 KB)
- [tools-plotmerge](stable/tools/plotmerge.md): the plotmerge tool: the sweep in one file, as a copy elsewhere or a YODA version (0 KB)
- [tools-pythia](stable/tools/pythia.md): the pythia tool and App_Pythia: its card, what the runner owns, dealing events, the sidecar, what running it taught us (5 KB)
- [tools-rivet](stable/tools/rivet.md): the rivet tool: analyses and options, shards and how many, counts; what running it taught us (3 KB) ⟵ live: live-rivet-flags, live-shards
- [tools-sherpa](stable/tools/sherpa.md): the sherpa tool: YAML cards, what the plan owns, the cached integration, progress, several Sherpas for one curve (3 KB)
- [tools-whizard](stable/tools/whizard.md): the whizard tool: SINDARIN point cards, beams by name, what the plan owns, its limits (2 KB)
- [tools-yd2rt](stable/tools/yd2rt.md): the yd2rt tool and App_yd2rt: YODA to ROOT, merging a sweep into one file (1 KB)

## stable/setup

- [base](stable/setup/base.md): the conda base: what it holds, what stays the OS's, updating it, and base=system (2 KB) ⟵ live: live-recipes-2026-12
- [build-fixes-generators](stable/setup/build-fixes-generators.md): why the generator recipes are written as they are: each problem a build hit and what is done about it (5 KB) ⟵ live: live-recipes-2026-12
- [build-fixes](stable/setup/build-fixes.md): why the core recipes are written as they are: each problem a build hit and what is done about it (5 KB) ⟵ live: live-recipes-2026-12
- [cluster](stable/setup/cluster.md): Heimdall on a cluster without sudo: an image or a user-space build, filesystems, what has been proven (3 KB) ⟵ live: live-chain-scopes, live-cluster-hpc-proven, live-cluster-hpc, live-concurrency, live-image-route, live-site-role, live-sites, live-slurm-watch, live-sync, live-twins
- [environment](stable/setup/environment.md): gjallarhorn, the shell's environment, heimdall utils build, bifrost, recognised work dirs, every environment variable (5 KB) ⟵ live: live-image-route, live-plot-completion
- [fresh-machine](stable/setup/fresh-machine.md): from a clone to a working Heimdall on a new machine: what you need, the build, a first work dir, the checks (3 KB)
- [images](stable/setup/images.md): Heimdall and Himinbjorg as one Apptainer image: building, using, what it can and cannot do (2 KB)
- [platforms](stable/setup/platforms.md): what differs on Ubuntu and on macOS; what is proven and what is not (2 KB) ⟵ live: live-recipes-2026-12
- [stack](stable/setup/stack.md): how build_stack.py builds the stack: settings and their layers, cores, resuming, downloads, adding a package, what each package is (7 KB) ⟵ live: live-recipes-2026-12, live-site-role
- [toolkits](stable/setup/toolkits.md): which set of packages to build: every toolkit, writing your own, isolated stacks, ready-made from conda-forge (4 KB) ⟵ live: live-recipes-2026-12
- [updates](stable/setup/updates.md): keeping a cluster site current: Heimdall's code and Himinbjorg's stack (newer tools, new tools), on a native site and on an image site (5 KB)
- [verify](stable/setup/verify.md): how to check a new or changed machine: doctor, the support matrix, the tests, and comparing physics against a kept point (2 KB)

## stable/internals

- [build](stable/internals/build.md): make, heimdall utils build, the rules, // requires:, the flag cache, and what rebuilds what (5 KB)
- [caches](stable/internals/caches.md): the prepare cache: what it keeps, its key, what counts as a hit (2 KB)
- [connections](stable/internals/connections.md): how tools connect: FIFOs, files, products, the rules checked at plan time, the context file, sharding (3 KB)
- [cxx-kits](stable/internals/cxx-kits.md): writing C++ here: Module.hh, integrated programs, Status.hh and the status protocol, heimdallkit (6 KB)
- [data-model](stable/internals/data-model.md): the runner's types, which module owns each, and what each holds (4 KB) ⟵ live: live-stats-sets, live-stats-store
- [docs-system](stable/internals/docs-system.md): how the docs are generated and checked; the page model, the map, the drift report, the site (2 KB)
- [engine](stable/internals/engine.md): the plot engine inside: a page's numbers from its YODA inputs, in Paint's order; its files, its loading, heat maps; what is load-bearing (6 KB) ⟵ live: live-stats-sets, live-stats-store
- [events](stable/internals/events.md): how a tool's status reaches the views: pipes, filter rules, digests, the event stream and its listeners (10 KB) ⟵ live: live-drawing, live-runs-controls, live-watch-eta
- [extending](stable/internals/extending.md): how to add a standard tool, a metric or a figure class, and what each must touch (4 KB) ⟵ live: live-stats-sets
- [failures](stable/internals/failures.md): how a chain of processes fails and how each way is handled; attribution; exit codes (2 KB)
- [identity](stable/internals/identity.md): what a point's identity hashes, how seeds follow from it, what skips a point and what reruns it; the library key; a Run's baseline, which is no identity (8 KB) ⟵ live: live-seeds-library, live-shards
- [layout](stable/internals/layout.md): Heimdall's folders, Himinbjorg's and a work dir's; what is in git; how the roots are found; where a run's files go (5 KB)
- [live-runs](stable/internals/live-runs.md): a run as a worker and a client; a plot job; signals and pausing; the run registry, an entry, its state and its stage as values (10 KB) ⟵ live: live-concurrency, live-runs-controls
- [plot-backends](stable/internals/plot-backends.md): how matplotlib, the one drawer, draws every page from the engine's numbers and one style; its pool, same bytes for the same page, its failures (3 KB) ⟵ live: live-axes, live-canonical, live-drawing, live-fits, live-legend, live-mpl-native, live-pads, live-stats-speed, live-sweep-colours, live-working
- [plot-stage](stable/internals/plot-stage.md): the plot stage inside: members, page documents, the engine's numbers, drawing, its lock and steps, when statistics are measured or kept, what a record gives a drawing (9 KB) ⟵ live: live-drawing, live-plot-inputs, live-stamps, live-stats-sets, live-stats-store
- [provenance](stable/internals/provenance.md): what a run records and where: provenance.json, attempts.jsonl, points.json, mark, identity.json (7 KB) ⟵ live: live-runs-controls
- [run-flow](stable/internals/run-flow.md): a run from command to pages: configuration then execution, planning, which Run, one point, scopes, points at once, several runs, combine, and where each check lives (12 KB) ⟵ live: live-concurrency, live-shards, live-stats-sets
- [run-queue](stable/internals/run-queue.md): a run queued to another waits in its queue, last or first; a sweep of runs is such a queue; dispatch, cancel, prioritise, hold, and a queue lost to a reboot (10 KB) ⟵ live: live-concurrency, live-runs-controls
- [runner](stable/internals/runner.md): the runner's modules and ranks, what each owns, what plugins may import; the C++ files and what each links (12 KB) ⟵ live: live-colormaps, live-command-groups, live-shards
- [runs-listing](stable/internals/runs-listing.md): heimdall runs: the current list and the history lists, a run's block, its colours and its end; a run's name by its form; resuming, running again, changing its points while it runs (9 KB) ⟵ live: live-runs-controls, live-twins
- [stages](stable/internals/stages.md): a job's seven stages, walked in order, each a unit with one outcome; which a job runs; what a points-only run writes (2 KB) ⟵ live: live-chain-scopes, live-stats-sets
- [testing](stable/internals/testing.md): the test suites, how they isolate themselves, the gates, and what holds the docs (7 KB)
- [tool-contract](stable/internals/tool-contract.md): what a tool folder holds, the search path, every tool.toml section and key, render.py, providers, and what the runner does per point (11 KB) ⟵ live: live-shards
- [views](stable/internals/views.md): the views of a run's event stream: one reducer and a renderer, the same in the run, in heimdall runs -w and over a journal (4 KB)

## stable/design/decisions

- [decisions-architecture](stable/design/decisions/architecture.md): why Heimdall is shaped as it is: processes, one flat runner, no libraries, where things live (4 KB)
- [decisions-chain](stable/design/decisions/chain.md): why tools connect and run as they do: FIFOs, stages, shards, context files, tool folders (2 KB)
- [decisions-drawing](stable/design/decisions/drawing.md): why pages are drawn as they are: the backends there were, Paint and its retirement, one drawer and one style, the engine's port (4 KB) ⟵ live: live-fills
- [decisions-errand-file](stable/design/decisions/errand-file.md): why an errand file is read as it is: forms, imports, vars, defaults, paths (9 KB)
- [decisions-identity](stable/design/decisions/identity.md): why identity, seeds and skipping work as they do (5 KB)
- [decisions-plots](stable/design/decisions/plots.md): why plots and figures work as they do: labels, sets, figures, plot documents, looks, the plot command (the drawer: decisions-drawing) (9 KB) ⟵ live: live-batch
- [decisions-quantities](stable/design/decisions/quantities.md): why sweeps, quantities and points work as they do (2 KB)
- [decisions-reports](stable/design/decisions/reports.md): why heimdall u-res report works as it does (3 KB)
- [decisions-run](stable/design/decisions/run.md): why a run plans and records as it does: records, logs, serials, stages, the command line (10 KB)
- [decisions-stack](stable/design/decisions/stack.md): why the stack is built as it is: recipes, toolkits, the conda base, Himinbjorg, images, the cluster (3 KB)
- [decisions-statistics](stable/design/decisions/statistics.md): why the statistics and the ranking work as they do: what is measured, the summary, the loss, gates, marginals, the method record (11 KB) ⟵ live: live-stratum
- [decisions-watching](stable/design/decisions/watching.md): why a run is shown and followed as it is: views, the event stream, the registry, workers, queues, pausing and stopping (8 KB)

## stable/design

- [glossary](stable/design/glossary.md): Heimdall's words beyond the model's core vocabulary; the core ones are in the model page (5 KB) ⟵ live: live-batch, live-stratum, live-views-words
- [history](stable/design/history.md): where Heimdall came from, in a dozen lines (1 KB)
- [principles](stable/design/principles.md): the principles behind Heimdall's shape, each with what it buys and what it costs (4 KB)
- [refused](stable/design/refused.md): what Heimdall deliberately does not do, and why (1 KB)

## live

- [live-axes](live/axes.md): tick labels on a pad's edge rest inside it; a grid per axis and pad in its own look; categorical and integer x axes (4 KB)
- [live-bars-end](live/bars-end.md): the per-page bar graphs end (round 50 P2): the strata view instead; [stats] bars, --no-stat-bars refused; a report's sections name a set's views (5 KB)
- [live-batch](live/batch.md): a plot set's page folder is a batch, no longer a cell (round 50 P5, R42 Q1): code, messages, keys' docs; a report section's cells is batches; no path or stored name moves (3 KB)
- [live-canonical](live/canonical.md): round 32's canonical nine: split data errors, asymmetric errors, a label block, the y exponent, aligned titles, normalise rules, flow, Petroff palettes, file metadata (4 KB)
- [live-chain-scopes](live/chain-scopes.md): pre and post written as the chain's { before } first entry and { after } last entry; [errand] before/after; pre/post read until 2027-01-01 (3 KB)
- [live-cluster-hpc-proven](live/cluster-hpc-proven.md): what heimdall cluster proved on a real Slurm site (hpc): the site's facts, the stack built in jobs, the Demo's 4 points and finish, the probe's table (3 KB)
- [live-cluster-hpc](live/cluster-hpc.md): heimdall cluster safe on a real Slurm site: refusals, a guard that fails closed, status from the record, cores = 0, the CPU line, the bootstrap, the probe (11 KB)
- [live-colormaps](live/colormaps.md): colour maps, one registry: matplotlib's, Crameri's and a style's own, by name (with _r) or stops, for heat.map, curves.colormap, [stats] landscape_map and the report (5 KB)
- [live-command-groups](live/command-groups.md): the command groups utils, u-res, u-rec, u-lib and u-env, the moved names' hidden aliases, and u-lib archive and reinstate (7 KB)
- [live-concurrency](live/concurrency.md): concurrent sessions and cores: a point re-checked under its lock, --here beside a live submission, the prepare wait, usable cores, core_weight, the bus's writers (7 KB)
- [live-drawing](live/drawing.md): drawing as jobs: one graph a pass, one forkserver pool a command, the budget, failures and stops (12 KB)
- [live-fills](live/fills.md): a fill, a shading between curves and a band drawn alike: solid, outline, hatch or solid under hatch; a hatch's own colour, alpha and width (3 KB)
- [live-fits](live/fits.md): fits of a page's curves: polynomials by numpy, other models by iminuit; drawn, shown and written to fits.csv (4 KB)
- [live-image-route](live/image-route.md): design 19 P3 as built: the program root apart from the state root, the shim (`--install-shim`), Slurm on the host by its relay (10 KB)
- [live-landscape](live/landscape.md): the tuning landscape, retired into the duet view (round 44): its pair grid, sides and csv as they were, and where each went (6 KB)
- [live-legend](live/legend.md): the legend's header gap and scale; fill styles; a stack of curves; the fixed quantities shown; which varied quantities an entry names; a hidden quantity's key (7 KB)
- [live-looks](live/looks.md): the looks' vocabulary: look.toml's kinds and keys for every owner, the grammars in code, one checker of a style layer (5 KB)
- [live-metrics-more](live/metrics-more.md): round 50's opt-in metrics (w1_shift, runs_z, bump_z, band_depth, pooled) and aggregates (cct, tippett over metrics with a null, V594) (4 KB)
- [live-mpl-native](live/mpl-native.md): matplotlib in its own terms: no pyplot, a figure of its own per page; one tick grammar for every axis; the ROOT-worded keys renamed (7 KB)
- [live-pads](live/pads.md): pads under the main frame as a list, each against its own reference: a ratio, a difference or a pull (4 KB)
- [live-parallel-paths](live/parallel-paths.md): the parallel view's lines straight, smooth or as field lines, [parallel] paths and field_fan; its words axes in their numbers' order (3 KB)
- [live-plot-completion](live/plot-completion.md): heimdall plot completes an Errand by its folder in records/ and results/ (zeus/sherpa), never by its errand file's name, as stats and rank already did (1 KB)
- [live-plot-inputs](live/plot-inputs.md): every YODA product a point writes is drawn, assembled per point; plot_from names which; .yoda.gz read; yodas in the plot document (5 KB)
- [live-plot-numbers](live/plot-numbers.md): plot reads its numbers from a stat set: which set, the legend's numbers by (point, observable), "–" where it lacks one, the lens; ♦, rank order, highlight; view figures (6 KB)
- [live-plot-off](live/plot-off.md): plot and stats are on by default; how to leave them out per file, per configuration or per job, and what still happens (2 KB)
- [live-quantity-labels](live/quantity-labels.md): a quantity's label, LaTeX shown wherever a reader sees the quantity; the vocabulary's labels; an axis's unit (4 KB)
- [live-rank-reads](live/rank-reads.md): rank reads a set's tables as measured (round 50 P3): --within Q=V, a stratum's board at its places; --analysis ID, an analysis' tables; --by-page is --by-observable (2 KB)
- [live-recipes-2026-12](live/recipes-2026-12.md): the recipes moved to the releases of 2026-12-02 (ROOT 6.42.00 among them), unbuilt; iminuit a framework package (5 KB)
- [live-rivet-flags](live/rivet-flags.md): [tools.<rivet>] flags: more of rivet's own command-line flags, placed before the analyses (1 KB)
- [live-runs-controls](live/runs-controls.md): heimdall runs JOB, --pause, --queued-to on --resume and --again, the runs ended in the last 8 hours, --jobs --force, --clean and the grand queue (8 KB)
- [live-scales](live/scales.md): a colour scale's range, one rule for every scale: the values' least to greatest, floored by min_spread, centred, clipped to its kind, said when widened (4 KB)
- [live-seeds-library](live/seeds-library.md): a point from the library keeps the seed it was made with, a seed = "random" point too: the library key holds the seed rule, not a drawn value (1 KB)
- [live-shards-views](live/shards-views.md): design 22 P5 as built: merged points and their shards drawn, a set's <point>/<shard>, an old Run's combined groups, shards counted in status and runs (3 KB)
- [live-shards](live/shards.md): design 22 as built: copies (once shards); mergers and a tool's [shard]; a point planned as its shards and merges, run shard by shard, merged by whoever ends the last (12 KB)
- [live-site-role](live/site-role.md): Heimdall knows its role on a Slurm site: a login node sends runs and stack builds to Slurm by itself, --here keeps one there; a compute node never submits (3 KB)
- [live-sites](live/sites.md): design 19 as built: run --with slurm and [run] with, its workers, [slurm] (once [cluster]), $HIMINBJORG (once $HEIMDALL_MACHINE), the old names read and said (12 KB)
- [live-slurm-watch](live/slurm-watch.md): round 47 (design 24) as built: heimdall run keeps to running; a Slurm submission looked at, cancelled and synced by heimdall runs, a site probed by heimdall utils sites --probe (8 KB)
- [live-sources](live/sources.md): Rivet's reference data as data: overlay --ref ANALYSIS[:GLOB] and --data FILE; a rivet:<Analysis> value in [plot.data].map (2 KB)
- [live-stamps](live/stamps.md): stats' two stamps: the numbers' (no look) and a drawing's (stamps.json); what a rerun keeps, draws again and says; --redraw (5 KB)
- [live-stats-analyses](live/stats-analyses.md): a ranked stat set's analyses as a registry, each a pure function of the ranked set to its tables; the duet matrix's axis split (9 KB)
- [live-stats-chain](live/stats-chain.md): a stat set's ranking as a chain of registry means with their weights; coverage any, within's boards, the record by step (4 KB)
- [live-stats-forms](live/stats-forms.md): round 42's bridged stats forms refused (round 50 P6, Z1): each old form names its new one and forge/rewrites/stats_forms.py, which rewrites a work dir's files (3 KB)
- [live-stats-sets](live/stats-sets.md): stats decoupled from plot sets: lenses, references and the page-free measure; a number belongs to (point, observable, lens) (10 KB)
- [live-stats-speed](live/stats-speed.md): the stats stage's bar graphs drawn in a pool; bars.py cut in four; best points per quantity value; a page's leaderboard (6 KB)
- [live-stats-store](live/stats-store.md): the measurement store, a job a point; the Run table; a statistics folder of an older format removed (4 KB)
- [live-stratum](live/stratum.md): a stat set's column `cell` is `stratum` (round 50 P8.1): the stored tables, the engine's names, rank's JSON; tables of format 5; head_to_head's "<stratum>/<object>" (3 KB)
- [live-sweep-colours](live/sweep-colours.md): a sweep's curves coloured by its value from a colour map, with a colour bar in place of their legend entries (3 KB)
- [live-sync](live/sync.md): design 19 P5 as built: a site's clients in machine.toml, [slurm] sync, the sync job after the finish job, --sync by hand, the probe's reach row; a site updated by git pull (5 KB)
- [live-twins](live/twins.md): design 19 P4 as built: [sites] in machine.toml and heimdall.toml, profiles and the master, the twin, run --on, retrieve, <site>:A/E/R, unify (7 KB)
- [live-unused-quantities](live/unused-quantities.md): a quantity no configuration varies or fixes is said once and left unused, not refused; it is in no card or identity (2 KB)
- [live-views-words](live/views-words.md): the words stats' views brought: panel, chart, heat map, form, view, composition, encoding (1 KB)
- [live-views](live/views.md): stats' views: the catalogue as data and a set's views; forms draw tables and compute nothing, compositions place them; the marks, one scale a figure, the CSV as drawn (12 KB)
- [live-watch-eta](live/watch-eta.md): the live view's summary line ends in a rough time left: the events left over the events a second now (2 KB)
- [live-working](live/working.md): each page's numbers beside it as a csv, and a working file marking what the engine did to them (3 KB)
