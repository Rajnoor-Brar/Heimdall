# Map

Generated: `heimdall build --framework docs`. One line a page: what it holds, its size.
`⟵ live:` a live doc changes that page, and wins until crystallised (see `work`).

## rules

- [code](rules/code.md): how code here is written; rules that hold across modules and are not visible from one file (2 KB)
- [invariants](rules/invariants.md): what must never happen in this repo and on this machine, and why; read before acting (3 KB)
- [work](rules/work.md): where work in progress lives; the pipeline from audit or spec to a closed round; the live-doc format; the crystallise protocol (9 KB)
- [writing](rules/writing.md): how a page is written, where a fact belongs, how anything cites anything (3 KB)

## client

- [context](client/CONTEXT.md): what an AI working in a work dir needs first; heimdall context prints it (13 KB)

## reference

- [commands](reference/commands.md): every heimdall command and its arguments (24 KB) ⟵ live: live-stat-bars
- [keys](reference/keys.md): every setting in one line each, for grep: key, type, default (12 KB)

## reference/settings

- [settings-cluster](reference/settings/cluster.md): every key of [cluster], for running a job on Slurm (4 KB)
- [settings-errand](reference/settings/errand.md): every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect (27 KB)
- [settings-plot](reference/settings/plot.md): every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect (37 KB) ⟵ live: live-drawing, live-stat-bars
- [settings-report](reference/settings/report.md): every key of a report's recipe: [report] and [[report.section]] (9 KB)
- [settings-stack](reference/settings/stack.md): every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them (6 KB)
- [settings-style](reference/settings/style.md): every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them (11 KB)
- [settings-tools](reference/settings/tools.md): every key of a [tools.<name>] table, and each standard tool's own options (5 KB)

## stable/start

- [everyday](stable/start/everyday.md): the everyday commands and what to write for the common needs, on one page (5 KB)
- [first-run](stable/start/first-run.md): a first run from a new work dir to drawn pages, what to look at, and how a job behaves on a terminal (4 KB) ⟵ live: live-drawing
- [model](stable/start/model.md): what Heimdall is, how a run works, the core vocabulary, and the three places files live (5 KB)

## stable/guide

- [chains](stable/guide/chains.md): chains of tools: file chains, other generators, comparing generators and setups, stages made once (5 KB)
- [errand-file](stable/guide/errand-file.md): an errand file's anatomy, a complete example, which value wins, imports and starting a new assignment (8 KB) ⟵ live: live-appendixes, live-assignment, live-bundles, live-points-grammar
- [guide-failures](stable/guide/failures.md): what to do when a point fails, and what each common refusal means (4 KB)
- [housekeeping](stable/guide/housekeeping.md): check, status, clean, reproduce, diff, and pinning which stack a study was made with (3 KB) ⟵ live: live-drawing
- [outputs](stable/guide/outputs.md): what a run writes and where: records, results, reports, cache; what is kept; what may be deleted (7 KB) ⟵ live: live-appendixes, live-disk, live-drawing, live-library-modes, live-records
- [overlay](stable/guide/overlay.md): heimdall overlay: any YODA or ROOT files on one page, with no errand file (1 KB) ⟵ live: live-drawing
- [paths](stable/guide/paths.md): how a path in an errand file resolves, how a Run's folder is named, and every placeholder (7 KB) ⟵ live: live-assignment
- [plots-across](stable/guide/plots-across.md): the Runs of an errand on one page: [plot.across], @events, @mark, [from], prefer and ignore (4 KB)
- [plots-curves](stable/guide/plots-curves.md): curves' labels and looks, per quantity value, per tag across Runs, and bands (4 KB) ⟵ live: live-trimmed-document
- [plots-data](stable/guide/plots-data.md): reference data on pages, why the map is explicit, and ratio pads (1 KB)
- [plots-figures](stable/guide/plots-figures.md): figure classes and what each builds, types, and how a figure inherits [plot] (6 KB) ⟵ live: live-drawing
- [plots-sets](stable/guide/plots-sets.md): pages of chosen points: the totality set, named sets with page axes and curve groups, where, a list of pages, derived axes, looks, short forms, split (10 KB) ⟵ live: live-bundles, live-points-grammar
- [plots-statistics](stable/guide/plots-statistics.md): the numbers behind each page: when a set is measured, [stats], statistics.csv's columns and sidecar, the metrics, the bar graphs (7 KB) ⟵ live: live-stat-bars
- [plots-style](stable/guide/plots-style.md): how a page's look is layered, a style file, legends outside the frame, and seeing the merged style (8 KB) ⟵ live: live-drawing
- [plots-summary](stable/guide/plots-summary.md): a set's summary: summary.pdf typeset by pdflatex, summary.html, its sections and leaderboard, density, its words, and what happens without TeX (6 KB)
- [plots](stable/guide/plots.md): how a run's pages get made, and how to get the ones you want; objects, figures, pages and sets (9 KB) ⟵ live: live-drawing, live-trimmed-document
- [programs](stable/guide/programs.md): your own programs in a chain: a module, an integrated program, an exec tool, a tool folder of your own (4 KB)
- [ranking](stable/guide/ranking.md): the Grand Ranking: how statistics.csv becomes each point's loss and rank; costs, gates, the leaderboard, marginals, baseline, the method record, heimdall rank (10 KB)
- [reports](stable/guide/reports.md): heimdall report: an A4 report of Runs' pages and numbers; recipes, sections, what it draws for itself, where it is built (8 KB) ⟵ live: live-drawing
- [results-python](stable/guide/results-python.md): reading a run's results from Python, for notebooks and statistics tools (1 KB)
- [scale](stable/guide/scale.md): making a study bigger: more Rivets, several points at once, replicas and combine, seeds, several event counts, Slurm (6 KB)
- [sweeps](stable/guide/sweeps.md): recipes for varying things: grids, zips, fixed values, native keys, analysis options, several configurations, listed points (4 KB) ⟵ live: live-bundles, live-points-grammar
- [validation](stable/guide/validation.md): every rule checked at plan time, C1–C14, with an example message (4 KB)
- [watching](stable/guide/watching.md): looking before running, subsets, reruns, following a job, and a Run's record as a config (6 KB)

## stable/tools

- [tools-delphes](stable/tools/delphes.md): the delphes tool: it reads a file, never a FIFO; its card and count check (1 KB)
- [tools-exec](stable/tools/exec.md): the exec tool: any executable; heimdallkit; turning a program into a tool folder of your own (1 KB)
- [tools-herwig](stable/tools/herwig.md): the herwig tool: read and run, beams in Herwig's slots, its four PDF objects, the repository (2 KB)
- [tools-madgraph](stable/tools/madgraph.md): the madgraph tool: proc card, launch script, the cached process directory, showering its LHE (1 KB)
- [tools-merge](stable/tools/merge.md): the merge tool: rivet-merge, in post; also what shards, combine and merged figures use (1 KB)
- [tools-module](stable/tools/module.md): the module tool: running a Module.hh program; its config, counts and integrated programs (1 KB)
- [tools-overview](stable/tools/overview.md): the standard tools at a glance; tools, packages and libraries; what is not a tool (4 KB)
- [tools-plotmerge](stable/tools/plotmerge.md): the plotmerge tool: the sweep in one file, as a copy elsewhere or a YODA version (0 KB)
- [tools-pythia](stable/tools/pythia.md): the pythia tool and App_Pythia: its card, what the runner owns, dealing events, the sidecar, what running it taught us (5 KB) ⟵ live: live-inert-keys
- [tools-rivet](stable/tools/rivet.md): the rivet tool: analyses and options, shards and how many, counts; what running it taught us (3 KB)
- [tools-sherpa](stable/tools/sherpa.md): the sherpa tool: YAML cards, what the plan owns, the cached integration, progress, several Sherpas for one curve (3 KB)
- [tools-whizard](stable/tools/whizard.md): the whizard tool: SINDARIN point cards, beams by name, what the plan owns, its limits (2 KB)
- [tools-yd2rt](stable/tools/yd2rt.md): the yd2rt tool and App_yd2rt: YODA to ROOT, merging a sweep into one file (1 KB)

## stable/setup

- [base](stable/setup/base.md): the conda base: what it holds, what stays the OS's, updating it, and base=system (2 KB)
- [build-fixes-generators](stable/setup/build-fixes-generators.md): why the generator recipes are written as they are: each problem a build hit and what is done about it (5 KB)
- [build-fixes](stable/setup/build-fixes.md): why the core recipes are written as they are: each problem a build hit and what is done about it (5 KB)
- [cluster](stable/setup/cluster.md): Heimdall on a cluster without sudo: an image or a user-space build, filesystems, what has been proven (2 KB)
- [environment](stable/setup/environment.md): gjallarhorn, the shell's environment, heimdall build, bifrost, recognised work dirs, every environment variable (5 KB)
- [fresh-machine](stable/setup/fresh-machine.md): from a clone to a working Heimdall on a new machine: what you need, the build, a first work dir, the checks (3 KB)
- [images](stable/setup/images.md): Heimdall and Himinbjorg as one Apptainer image: building, using, what it can and cannot do (2 KB)
- [platforms](stable/setup/platforms.md): what differs on Ubuntu and on macOS; what is proven and what is not (2 KB)
- [stack](stable/setup/stack.md): how build_stack.py builds the stack: settings and their layers, cores, resuming, downloads, adding a package, what each package is (7 KB)
- [toolkits](stable/setup/toolkits.md): which set of packages to build: every toolkit, writing your own, isolated stacks, ready-made from conda-forge (4 KB)
- [verify](stable/setup/verify.md): how to check a new or changed machine: doctor, the support matrix, the tests, and comparing physics against a kept point (2 KB)

## stable/internals

- [build](stable/internals/build.md): make, heimdall build, the rules, // requires:, the flag cache, and what rebuilds what (4 KB)
- [caches](stable/internals/caches.md): the prepare cache: what it keeps, its key, what counts as a hit (2 KB)
- [connections](stable/internals/connections.md): how tools connect: FIFOs, files, products, the rules checked at plan time, the context file, sharding (3 KB)
- [cxx-kits](stable/internals/cxx-kits.md): writing C++ here: Module.hh, integrated programs, Status.hh and the status protocol, heimdallkit (6 KB)
- [data-model](stable/internals/data-model.md): the runner's types, which module owns each, and what each holds (4 KB)
- [docs-system](stable/internals/docs-system.md): how the docs are generated and checked; the page model, the map, the drift report, the site (2 KB)
- [events](stable/internals/events.md): how a tool's status reaches the views: pipes, filter rules, digests, the event stream and its listeners, the views (12 KB) ⟵ live: live-event-volume, live-records
- [extending](stable/internals/extending.md): how to add a standard tool, a plot backend or a figure class, and what each must touch (4 KB)
- [failures](stable/internals/failures.md): how a chain of processes fails and how each way is handled; attribution; exit codes (2 KB)
- [identity](stable/internals/identity.md): what a point's identity hashes, how seeds follow from it, what skips a point and what reruns it; the library key; a Run's baseline, which is no identity (8 KB) ⟵ live: live-inert-keys, live-library-modes
- [layout](stable/internals/layout.md): Heimdall's folders, Himinbjorg's and a work dir's; what is in git; how the roots are found; where a run's files go (5 KB) ⟵ live: live-assignment
- [live-runs](stable/internals/live-runs.md): a run as a worker and a client; a plot job; signals and pausing; the run registry, an entry, its state and its stage as values (8 KB) ⟵ live: live-disk, live-event-volume, live-records, live-run-chains, live-test-scope
- [paint](stable/internals/paint.md): Paint inside: the order of a page's arithmetic, drawing, heat maps, dumps; what is load-bearing (7 KB) ⟵ live: live-engine
- [plot-backends](stable/internals/plot-backends.md): how the backends beside Paint draw the same pages from one look, with Paint's ranges (2 KB) ⟵ live: live-drawing, live-engine
- [plot-stage](stable/internals/plot-stage.md): the plot stage inside: members, the merged sweep, page documents, drawing, its lock and steps, when statistics are measured or kept, what a record gives a drawing (9 KB) ⟵ live: live-drawing, live-trimmed-document
- [provenance](stable/internals/provenance.md): what a run records and where: provenance.json, attempts.jsonl, points.json, mark, identity.json (4 KB) ⟵ live: live-records
- [run-flow](stable/internals/run-flow.md): a run from command to pages: configuration then execution, planning, which Run, one point, scopes, points at once, several runs, combine, and where each check lives (11 KB) ⟵ live: live-appendixes, live-library-modes, live-points-grammar, live-records
- [run-queue](stable/internals/run-queue.md): a run queued to another waits in its queue, last or first; a sweep of runs is such a queue; dispatch, cancel, prioritise, hold, and a queue lost to a reboot (9 KB) ⟵ live: live-queue-asks, live-run-chains
- [runner](stable/internals/runner.md): the runner's modules and ranks, what each owns, what plugins may import; the C++ files and what each links (12 KB) ⟵ live: live-drawing, live-queue-asks
- [runs-listing](stable/internals/runs-listing.md): heimdall runs: the current list and the history lists, a run's block, its colours and its end; a run's name by its form; resuming, running again, changing its points while it runs (8 KB) ⟵ live: live-run-chains
- [stages](stable/internals/stages.md): a job's seven stages, walked in order, each a unit with one outcome; which a job runs; what a points-only run writes (2 KB)
- [testing](stable/internals/testing.md): the test suites, how they isolate themselves, the gates, and what holds the docs (5 KB) ⟵ live: live-static-checks, live-suites, live-test-scope
- [tool-contract](stable/internals/tool-contract.md): what a tool folder holds, the search path, every tool.toml section and key, render.py, providers, and what the runner does per point (11 KB) ⟵ live: live-inert-keys

## stable/design/decisions

- [decisions-architecture](stable/design/decisions/architecture.md): why Heimdall is shaped as it is: processes, one flat runner, no libraries, where things live (4 KB)
- [decisions-chain](stable/design/decisions/chain.md): why tools connect and run as they do: FIFOs, stages, shards, context files, tool folders (2 KB)
- [decisions-errand-file](stable/design/decisions/errand-file.md): why an errand file is read as it is: forms, imports, vars, defaults, paths (7 KB)
- [decisions-identity](stable/design/decisions/identity.md): why identity, seeds and skipping work as they do (4 KB)
- [decisions-plots](stable/design/decisions/plots.md): why plots and figures work as they do: backends, labels, sets, plot documents, looks, the plot command (statistics and ranking: decisions-statistics) (11 KB)
- [decisions-quantities](stable/design/decisions/quantities.md): why sweeps, quantities and points work as they do (2 KB)
- [decisions-reports](stable/design/decisions/reports.md): why heimdall report works as it does (3 KB)
- [decisions-run](stable/design/decisions/run.md): why a run plans and records as it does: records, logs, serials, stages, the command line (9 KB)
- [decisions-stack](stable/design/decisions/stack.md): why the stack is built as it is: recipes, toolkits, the conda base, Himinbjorg, images, the cluster (3 KB)
- [decisions-statistics](stable/design/decisions/statistics.md): why the statistics and the ranking work as they do: what is measured, the summary, the loss, gates, marginals, the method record (10 KB)
- [decisions-watching](stable/design/decisions/watching.md): why a run is shown and followed as it is: views, the event stream, the registry, workers, queues, pausing and stopping (7 KB)

## stable/design

- [glossary](stable/design/glossary.md): Heimdall's words beyond the model's core vocabulary; the core ones are in the model page (5 KB) ⟵ live: live-appendixes
- [history](stable/design/history.md): where Heimdall came from, in a dozen lines (1 KB)
- [principles](stable/design/principles.md): the principles behind Heimdall's shape, each with what it buys and what it costs (4 KB)
- [refused](stable/design/refused.md): what Heimdall deliberately does not do, and why (1 KB)

## live

- [live-appendixes](live/appendixes.md): a Run's folder is <prefix tags>_<folder>_<suffix tags>: prefix and suffix name quantities, serial and events; unset, NN_<folder> as before (5 KB)
- [live-assignment](live/assignment.md): an errand's assignment names where its Runs go, not where its file is; left out, it is the file's folder under configs/ (2 KB)
- [live-bundles](live/bundles.md): one value spec chooses a quantity's values everywhere (sets, fixed, --points q=); a quantity's bundles name groups of its values, read with it and written into the plot document (3 KB)
- [live-disk](live/disk.md): a full disk is one line, not a traceback; a free-space floor refuses a run or a drawing first; a set's files written whole, its stamp out first and in last (4 KB)
- [live-drawing](live/drawing.md): how mpl, the one drawer, draws a Run's pages: [plot] has no backend, and its pages are at plots/<set>/ with no backend level; its pool takes the cores of the process's affinity, capped by [plot] workers; a redraw is the same bytes (5 KB)
- [live-engine](live/engine.md): the numpy engine: a page's numbers (curves as drawn, ranges, legend place, ratios, statistics) as Paint computes them, for any backend (6 KB)
- [live-event-volume](live/event-volume.md): the event streams grow with points, not events: σ throttled in the run log, the hub's backlog bounded, a repeated message said once and counted, heartbeats kept in the reader (4 KB)
- [live-inert-keys](live/inert-keys.md): a tool folder's [card] inert keys (Pythia's display settings) stay in the card and out of the identity; a prepare dir's path hashes as {prepared} (3 KB)
- [live-library-modes](live/library-modes.md): library takes true, false, "fill_only" (the old "only") and "existing_only", which links what the library holds and generates nothing; a point it lacks is recorded absent (2 KB)
- [live-points-grammar](live/points-grammar.md): points is one expression, a product {} or a sum [] of value specs; a product is axes, a sum one listed group filled from fixed; vary and exclude retired (4 KB)
- [live-queue-asks](live/queue-asks.md): a queue ask never replaces a pending one; every ask goes through jobqueue.ask, under the queue lock (2 KB)
- [live-records](live/records.md): what a Run's records, logs and channels hold and how they are written: folder names, relative manifests, one writer, the event contract (11 KB)
- [live-run-chains](live/run-chains.md): a run is a chain of attempts, its id its first attempt's; a resume and an --again add an attempt; history lists show a run once, with its attempts (3 KB)
- [live-stat-bars](live/stat-bars.md): "[stats] bars = false or --no-stat-bars measures a set without its per-page bar graphs; the tables and summary are kept" (2 KB)
- [live-static-checks](live/static-checks.md): the dev tools (ruff, mypy, pytest-xdist, jsonschema) in a venv of their own on the base's Python (3 KB)
- [live-suites](live/suites.md): the fast suite runs from the repo's root, integration's unmarked tests with it; the slow suite alone; -n gives each xdist worker its own scratch root (2 KB)
- [live-test-scope](live/test-scope.md): a watch socket counts for the registry its greeting names, so a test's listing never shows a user's run; every subprocess read as text names UTF-8 (3 KB)
- [live-trimmed-document](live/trimmed-document.md): a Run's plot.toml keeps only the looks and sets its points use ([plot] only_import_used, default true); a kept document gains new values' looks and never changes one written (2 KB)
