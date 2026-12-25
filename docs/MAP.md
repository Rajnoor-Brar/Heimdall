# Map

Generated: `heimdall build --framework docs`. One line a page: what it holds, its size.
`⟵ live:` a live doc changes that page, and wins until crystallised (see `work`).

## rules

- [code](rules/code.md): how code here is written; rules that hold across modules and are not visible from one file (3 KB)
- [invariants](rules/invariants.md): what must never happen in this repo and on this machine, and why; read before acting (3 KB)
- [work](rules/work.md): where work in progress lives; the pipeline from audit or spec to a closed round; the live-doc format; the crystallise protocol (10 KB)
- [writing](rules/writing.md): how a page is written, where a fact belongs, how anything cites anything (3 KB)

## client

- [context](client/CONTEXT.md): what an AI working in a work dir needs first; heimdall context prints it (14 KB)

## reference

- [colormaps](reference/colormaps.md): every colour map heat.map, curves.colormap, [stats] landscape_map and [report] take, by source (2 KB)
- [commands](reference/commands.md): every heimdall command and its arguments (25 KB)
- [documents-keys](reference/documents.md): every key of a document preset, a section preset, a block, a recipe and [layout] (7 KB)
- [files](reference/files.md): every table and key of a work dir's heimdall.toml and a machine's machine.toml: type, default, values, effect, which wins (12 KB)
- [keys](reference/keys.md): every setting in one line each, for grep: key, type, default (16 KB)

## reference/settings

- [settings-cluster](reference/settings/cluster.md): every key of [slurm], for running a job on Slurm (10 KB)
- [settings-errand](reference/settings/errand.md): every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect (35 KB)
- [settings-plot](reference/settings/plot.md): every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect (50 KB)
- [settings-report](reference/settings/report.md): every key of a report's recipe: [report] and [[report.section]] (9 KB)
- [settings-stack](reference/settings/stack.md): every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them (7 KB)
- [settings-stats-look](reference/settings/stats-look.md): every look key of stats' drawings (the views, landscapes, duets, the summary), nested as the file nests them (18 KB)
- [settings-style](reference/settings/style.md): every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them (22 KB)
- [settings-tools](reference/settings/tools.md): every key of a [tools.<name>] table, and each standard tool's own options (6 KB)

## reference

- [stats-views](reference/views.md): every stats view: the question it answers, what it reads and draws, when and where it is drawn (6 KB)

## stable/start

- [everyday](stable/start/everyday.md): the everyday commands and what to write for the common needs, on one page (6 KB) ⟵ live: live-commands, live-console
- [first-run](stable/start/first-run.md): a first run from a new work dir to drawn pages, what to look at, and how a Run behaves on a terminal (3 KB)
- [model](stable/start/model.md): what Heimdall is, how a run works, the core vocabulary, and the three places files live (5 KB)

## stable/guide

- [app](stable/guide/app.md): the console that heimdall opens: its pages, how a command is filled in and run, following a Run, the keys, [ui] (4 KB) ⟵ live: live-commands, live-console
- [chains](stable/guide/chains.md): chains of tools: file chains, other generators, comparing generators and setups, stages made once (5 KB) ⟵ live: live-cards
- [errand-file](stable/guide/errand-file.md): an errand file's anatomy, a complete example, which value wins, imports and starting a new assignment (11 KB) ⟵ live: live-cards
- [guide-failures](stable/guide/failures.md): what to do when a point fails, and what each common refusal means (3 KB)
- [housekeeping](stable/guide/housekeeping.md): check, status, clean, reproduce, diff, archiving an assignment and reinstating it, and pinning which stack a study was made with (4 KB) ⟵ live: live-commands, live-console
- [metrics](stable/guide/metrics.md): the metrics a stat set's rows hold: their categories and polarities, those scored by default, opting in, thresholds, edges (2 KB)
- [outputs](stable/guide/outputs.md): what a run writes and where: records, results, reports, cache; what is kept; what may be deleted; reading results from Python (9 KB) ⟵ live: live-commands
- [overlay](stable/guide/overlay.md): heimdall overlay: any YODA or ROOT files on one page, with no errand file (2 KB)
- [paths](stable/guide/paths.md): how a path in an errand file resolves, how a Run's folder is named, and every placeholder (7 KB)
- [plots-across](stable/guide/plots-across.md): the Runs of an errand on one page: [plot.across], @events, @mark, [from], prefer and ignore (4 KB)
- [plots-curves](stable/guide/plots-curves.md): curves' labels and looks, per quantity value, per tag across Runs, bands, fills and stacks, pads and fits, labels on the frame (6 KB)
- [plots-data](stable/guide/plots-data.md): reference data on pages, why the map is explicit, ratio pads, and the files plot reads: YODA, tables, HEPData, ROOT (6 KB)
- [plots-figures](stable/guide/plots-figures.md): figure classes and what each builds, a stat set's view copied among a plot set's pages, types, and how a figure inherits [plot] (6 KB)
- [plots-sets](stable/guide/plots-sets.md): pages of chosen points: the totality set, named sets with page axes and curve groups, where, a list of pages, derived axes, looks, short forms, split (12 KB)
- [plots-statistics](stable/guide/plots-statistics.md): a Run's numbers: observables, lenses and references, the measurement store, stat sets, when they are measured, statistics.csv and its sidecar, the analyses, the views, the metrics (12 KB)
- [plots-style](stable/guide/plots-style.md): how a page's look is layered and checked, a style file, axes, ticks and grids, the legend, colour by value and colour maps, stats' own look, and seeing the merged style (12 KB)
- [plots-summary](stable/guide/plots-summary.md): a set's summary, summary.html and .pdf, a documents preset: its parts, its recipe in [stats.summary], typesetting by latexmk, without TeX; the explorer beside it (9 KB)
- [plots](stable/guide/plots.md): how a run's pages get made, and how to get the ones you want; objects, figures, pages, batches and sets; turning plots off; a point's products; drawing elsewhere (12 KB) ⟵ live: live-commands
- [programs](stable/guide/programs.md): your own programs in a chain: a module, an integrated program, an exec tool, a tool folder of your own (4 KB)
- [rank](stable/guide/rank.md): heimdall rank: a measured set's leaderboard, marginals and baseline at the terminal, a Run's tables read back, --within and --analysis, --json (3 KB)
- [ranking](stable/guide/ranking.md): the Grand Ranking: how a stat set's statistics.csv becomes each point's loss and rank: the chain, weights, coverage, gates, strata, marginals, baseline, the method record (12 KB)
- [reports](stable/guide/reports.md): heimdall report: an A4 report of Runs' pages and numbers, the documents engine's report preset; recipes, sections, what it draws for itself, where it is built, its look (10 KB)
- [scale](stable/guide/scale.md): making a study bigger: copies of a tool, several points at once and their cores, shards and combine, the points library, seeds, several event counts (9 KB) ⟵ live: live-task-graph, live-test-run-fixes
- [sites](stable/guide/sites.md): running from this machine on another: a site and its profiles, the twin work dir, site init|send|do, retrieve and the inbox, reading <site>:A/E/R in place, unify (4 KB) ⟵ live: live-commands, live-console
- [slurm](stable/guide/slurm.md): a configuration on Slurm: run --with slurm, [slurm], the overseer's job and its foremen, sizes and the mix, time limits, a lost or waiting job, stopping, logs, the sync to a client (7 KB) ⟵ live: live-task-graph, live-test-run-fixes
- [sweeps](stable/guide/sweeps.md): recipes for points: the points expression (products and sums), value specs and bundles, fixed values, native keys, analysis options, several configurations (7 KB) ⟵ live: live-cards, live-task-graph
- [validation](stable/guide/validation.md): every rule checked at plan time, C1–C14, with an example message (5 KB)
- [watching](stable/guide/watching.md): looking before running, subsets, reruns, following a Run, asking it to stop or pause, and a Run's record as a config (6 KB) ⟵ live: live-commands, live-console

## stable/tools

- [tools-delphes](stable/tools/delphes.md): the delphes tool: it reads a file, never a FIFO; its card and count check (1 KB)
- [tools-exec](stable/tools/exec.md): the exec tool: any executable; heimdallkit; turning a program into a tool folder of your own (1 KB)
- [tools-hadd](stable/tools/hadd.md): the hadd tool: ROOT's hadd, a merger; Delphes's shard handler and its copies' merge (1 KB)
- [tools-herwig](stable/tools/herwig.md): the herwig tool: read and run, beams in Herwig's slots, its four PDF objects, the repository (2 KB) ⟵ live: live-cards
- [tools-madgraph](stable/tools/madgraph.md): the madgraph tool: proc card, launch script, the cached process directory, showering its LHE (1 KB)
- [tools-merge](stable/tools/merge.md): the merge tool: rivet-merge, a merger: in post, combine, Rivet's shards and copies, and a set's merge (1 KB)
- [tools-module](stable/tools/module.md): the module tool: running a Module.hh program; its config, counts and integrated programs (1 KB)
- [tools-overview](stable/tools/overview.md): the standard tools at a glance; tools, packages and libraries; what is not a tool (4 KB)
- [tools-plotmerge](stable/tools/plotmerge.md): the plotmerge tool: the sweep in one file, as a copy elsewhere or a YODA version (1 KB)
- [tools-pythia](stable/tools/pythia.md): the pythia tool and App_Pythia: its card, what the runner owns, dealing events, the sidecar, what running it taught us (5 KB) ⟵ live: live-cards, live-pythia-record
- [tools-rivet](stable/tools/rivet.md): the rivet tool: analyses, options and flags, copies and how many, its shards' merge modes, counts; what running it taught us (4 KB)
- [tools-rt2yd](stable/tools/rt2yd.md): the rt2yd tool: a ROOT file as a YODA file, so a chain ending in ROOT gives a point plot reads (1 KB)
- [tools-sherpa](stable/tools/sherpa.md): the sherpa tool: YAML cards, what the plan owns, the cached integration, progress, several Sherpas for one curve (3 KB)
- [tools-whizard](stable/tools/whizard.md): the whizard tool: SINDARIN point cards, beams by name, what the plan owns, its limits (2 KB) ⟵ live: live-cards
- [tools-yd2rt](stable/tools/yd2rt.md): the yd2rt tool and App_yd2rt: YODA to ROOT, merging a sweep into one file (1 KB)

## stable/setup

- [base](stable/setup/base.md): the conda base: what it holds, what stays the OS's, updating it, and base=system (3 KB)
- [build-fixes-generators](stable/setup/build-fixes-generators.md): why the generator recipes are written as they are: each problem a build hit and what is done about it (7 KB) ⟵ live: live-recipe-fixes-2026-12-25, live-recipes-2026-12-25
- [build-fixes-mac](stable/setup/build-fixes-mac.md): why the recipes build as they do on a Mac: each problem the arm64 build on the conda base hit, and what is done (6 KB)
- [build-fixes](stable/setup/build-fixes.md): why the core recipes are written as they are: each problem a build hit and what is done about it (7 KB) ⟵ live: live-recipe-fixes-2026-12-25, live-recipes-2026-12-25
- [cluster](stable/setup/cluster.md): Heimdall on a Slurm cluster without sudo: an image or a user-space build, a machine's role, the bootstrap, where a site's lines go, the probe, filesystems, what has been proven (8 KB)
- [environment](stable/setup/environment.md): gjallarhorn, the shell's environment, heimdall build, bifrost, recognised work dirs, every environment variable (6 KB)
- [fresh-machine](stable/setup/fresh-machine.md): from a clone to a working Heimdall on a new machine: what you need, the build, a first work dir, the checks (4 KB)
- [images](stable/setup/images.md): Heimdall and Himinbjorg as one Apptainer image: building, using, its shim on a site, the binds and the relay, a checkout over it, what it can and cannot do (6 KB)
- [platforms](stable/setup/platforms.md): what differs on Ubuntu and on macOS; what is proven and what is not (2 KB)
- [recipe-format](stable/setup/recipe-format.md): a recipe's keys, its releases and when blocks, the placeholders; where recipes live and how a machine adds its own (9 KB)
- [stack](stable/setup/stack.md): how build_stack.py builds the stack: settings and their layers, cores, resuming, downloads, adding a package, what each package is (9 KB) ⟵ live: live-recipe-fixes-2026-12-25, live-recipes-2026-12-25
- [toolkits](stable/setup/toolkits.md): which set of packages to build: every toolkit, writing your own, isolated stacks, ready-made from conda-forge (5 KB) ⟵ live: live-recipes-2026-12-25
- [updates](stable/setup/updates.md): keeping a cluster site current: Heimdall's code and Himinbjorg's stack (newer tools, new tools), on a native site and on an image site (6 KB)
- [verify](stable/setup/verify.md): how to check a new or changed machine: doctor, the support matrix, the tests, and comparing physics against a kept point (2 KB)

## stable/internals

- [build](stable/internals/build.md): make, heimdall build, the rules, // requires:, the flag cache, and what rebuilds what (5 KB)
- [caches](stable/internals/caches.md): the prepare cache: what it keeps, its key, what counts as a hit; the card checks' answers (2 KB) ⟵ live: live-task-graph
- [connections](stable/internals/connections.md): how tools connect: FIFOs, files, products, the rules checked at plan time, the context file, a tool's copies (4 KB)
- [cxx-kits](stable/internals/cxx-kits.md): writing C++ here: the files and what each links, Module.hh, integrated programs, Status.hh and the status protocol, heimdallkit (7 KB) ⟵ live: live-pythia-record
- [data-model](stable/internals/data-model.md): the runner's types, which module owns each, and what each holds (5 KB)
- [docs-system](stable/internals/docs-system.md): how the docs are generated and checked; the page model, the map, the drift report, the site (3 KB)
- [documents](stable/internals/documents.md): the documents engine inside: one tree from TOML presets, blocks, recipes, layout, prose; the TeX project, latexmk, Heimdall's TeX Live; the web shell, heimdall.js (9 KB)
- [engine](stable/internals/engine.md): the plot engine inside: a page's numbers from its YODA inputs, in Paint's order; its files, its loading, heat maps; what is load-bearing (6 KB)
- [events](stable/internals/events.md): what a tool says and how it is read (the status pipe, filters.toml), and Heimdall's logs: records, codes, criticality, intensity, packaging, reading them (6 KB)
- [extending](stable/internals/extending.md): how to add a standard tool, a metric or a figure class, and what each must touch (4 KB)
- [failures](stable/internals/failures.md): how a chain of processes fails and how each way is handled; attribution; exit codes (2 KB) ⟵ live: live-cards, live-test-run-fixes
- [identity](stable/internals/identity.md): what a point's identity hashes, how seeds follow from it, what skips a point and what reruns it; the library key; a Run's baseline, which is no identity (9 KB) ⟵ live: live-pythia-record
- [layout](stable/internals/layout.md): Heimdall's folders, Himinbjorg's and a work dir's; what is in git; how the roots are found; where a run's files go (6 KB)
- [live-runs](stable/internals/live-runs.md): a launch and its staff: initiator, overseer, foremen, workers; the wire between them; what happens when one of them dies; the end (6 KB) ⟵ live: live-test-run-fixes
- [plot-backends](stable/internals/plot-backends.md): how matplotlib draws every page from the engine's numbers and one style: its figures and layers, pads, sweeps, fits, the working twin; jobs, same bytes for the same page, failures (4 KB)
- [plot-stage](stable/internals/plot-stage.md): the plot stage inside: members and their inputs, page documents and batches, the numbers a page reads from its stat set, drawing as jobs, its lock and steps (10 KB)
- [provenance](stable/internals/provenance.md): what a run records and where: provenance.json, attempts.jsonl, points.json, configs, mark, identity.json (8 KB)
- [run-control](stable/internals/run-control.md): what can be asked of a live Run and how: asks as files, what a stop, a kill and a pause do, who may ask, asking a Run whose overseer waits or is gone (2 KB) ⟵ live: live-task-graph
- [run-flow](stable/internals/run-flow.md): a run from command to pages: configuration then launch, planning, which Run, scopes, one point, points at once, several configurations, merged points, where each check lives (10 KB) ⟵ live: live-task-graph
- [run-queue](stable/internals/run-queue.md): a Run's queue of tasks, work.db: the tasks of a Run, their states, which is handed out next, leases and fences, retries, spares, recovery; there is no queue of Runs (4 KB) ⟵ live: live-task-graph
- [run-tree](stable/internals/run-tree.md): a Run's folder: configs, points, live, logs, run; who writes each file and when; what may be deleted (4 KB)
- [runner](stable/internals/runner.md): the code in framework/ by layer, what each package and module owns, what may import what, what a plugin may import (7 KB)
- [runs-listing](stable/internals/runs-listing.md): how heimdall runs finds the Runs a machine knows, the state it gives each, and how a Run is named (2 KB)
- [slurm-staff](stable/internals/slurm-staff.md): a Run's staff on Slurm: the job scripts, how the overseer submits and gives up foremen, the socket between nodes, time limits, the overseer's handover (4 KB) ⟵ live: live-test-run-fixes
- [stages](stable/internals/stages.md): a Run's stages as tasks of one graph: their order, which a launch runs, what each waits for, what a points-only launch leaves (2 KB) ⟵ live: live-task-graph
- [testing](stable/internals/testing.md): the test suites, how they isolate themselves, the gates, and what holds the docs (7 KB)
- [tool-contract](stable/internals/tool-contract.md): what a tool folder holds, the search path, every tool.toml section and key, render.py, providers, and what the runner does per point (12 KB) ⟵ live: live-cards
- [views](stable/internals/views.md): how a Run is seen: the staff's .state files, the watcher that reads them, the app and the plain lines; who computes which number (3 KB)

## stable/design

- [concepts](stable/design/concepts.md): the ideas under Heimdall, away from its keys: a study as points in a space, identity as memory, a page as an argument, a loss as a verdict, a look as layers (10 KB)

## stable/design/decisions

- [decisions-app](stable/design/decisions/app.md): why the app and the watcher are as they are: numbers written by the staff, pages by what you work on, commands as lines, layout, colour, keys (3 KB)
- [decisions-architecture](stable/design/decisions/architecture.md): why Heimdall is shaped as it is: processes, one flat runner, no libraries, where things live (7 KB)
- [decisions-chain](stable/design/decisions/chain.md): why tools connect and run as they do: FIFOs, stages, shards, context files, tool folders (3 KB)
- [decisions-cluster](stable/design/decisions/cluster.md): why Heimdall runs on a Slurm cluster and on other sites as it does: a machine's role, submissions and workers, the probe, sync to a client, twins, the image route (9 KB)
- [decisions-drawing](stable/design/decisions/drawing.md): why pages are drawn as they are: the backends there were, Paint and its retirement, one drawer and one style, the engine's port (11 KB)
- [decisions-errand-file](stable/design/decisions/errand-file.md): why an errand file is read as it is: forms, imports, vars, defaults, paths (9 KB)
- [decisions-identity](stable/design/decisions/identity.md): why identity, seeds and skipping work as they do (5 KB)
- [decisions-launch](stable/design/decisions/launch.md): why the commands work as they do: one command tree, a launch's options, the late stages, the commands that read and change records, old Runs (3 KB)
- [decisions-plots](stable/design/decisions/plots.md): why plots and figures work as they do: labels, sets, figures, plot documents, looks, the plot command (the drawer: decisions-drawing) (11 KB)
- [decisions-quantities](stable/design/decisions/quantities.md): why sweeps, quantities and points work as they do (2 KB)
- [decisions-reports](stable/design/decisions/reports.md): why heimdall u-res report and the documents engine work as they do: one tree, two renderers, latexmk, the one shell (4 KB)
- [decisions-run](stable/design/decisions/run.md): why a run plans and records as it does: records, logs, serials, stages, the command line (12 KB)
- [decisions-stack](stable/design/decisions/stack.md): why the stack is built as it is: recipes, toolkits, the conda base, Himinbjorg, images, the cluster (4 KB)
- [decisions-staff](stable/design/decisions/staff.md): why a Run is worked on as it is: the task graph, work.db, overseer, foremen and workers, their wire, asks, spares, chains (6 KB)
- [decisions-stat-sets](stable/design/decisions/stat-sets.md): why statistics are measured once and drawn as views: the stamps, stat sets apart from plot sets, the ensemble, the ranking chain, analyses, forms and views (8 KB)
- [decisions-statistics](stable/design/decisions/statistics.md): why the statistics and the ranking work as they do: what is measured, the summary, the loss, gates, marginals, the method record (11 KB)
- [decisions-watching](stable/design/decisions/watching.md): why a run is shown and followed as it is: views, the event stream, the registry, workers, queues, pausing and stopping (11 KB)

## stable/design

- [glossary](stable/design/glossary.md): Heimdall's words beyond the model's core vocabulary; the core ones are in the model page (8 KB)
- [history](stable/design/history.md): where Heimdall came from, in a dozen lines (1 KB)
- [principles](stable/design/principles.md): the principles behind Heimdall's shape, each with what it buys and what it costs (4 KB)
- [refused](stable/design/refused.md): what Heimdall deliberately does not do, and why (1 KB)

## live

- [live-cards](live/cards.md): cards: where each line of a card stands and why (8 KB)
- [live-commands](live/commands.md): the commands' names and views: the groups gone, draw, show and library, the aliases, the view flags, the jobs (7 KB)
- [live-console](live/console.md): the console's popups, keys, dots and work dirs, how the Run page marks a sweep, what build --plan writes, and options by their whole names (5 KB)
- [live-pythia-record](live/pythia-record.md): App_Pythia mends Vincia's shared daughters before HepMC sees them, skips an event its reader cannot take, and says so; a tool's notice is recorded (2 KB)
- [live-recipe-fixes-2026-12-25](live/recipe-fixes-2026-12-25.md): LHAPDF's second data path, {cmake_prefix} joined by a colon, JETSCAPE's patch, and MadGraph 7 with everything its prompt would install (2 KB)
- [live-recipes-2026-12-25](live/recipes-2026-12-25.md): the releases listed on 2026-12-25, none built yet; Recola 2 with its model file, Sherpa 3.0.6 always with MPI, Professor from GitLab (2 KB)
- [live-task-graph](live/task-graph.md): what a task waits for, as a rule on each need; a prepare as its own task; task_order; needs between configurations; what a cancelled task fails; work.db's schema 3 (6 KB)
- [live-test-run-fixes](live/test-run-fixes.md): what the developer's test Runs of 2026-12-23 and 24 found, as it now is: a lost sbatch answer, jobs left, shared library shards, what a stop ends (7 KB)

## stable/examples

- [example-image](stable/examples/image.md): an Apptainer image of Heimdall and its stack, start to end: making it, running in it here, putting it on a cluster with its shim, driving that site, updating it (6 KB)
- [example-looks](stable/examples/looks.md): pages for a paper or a talk: the house look for every study, a style file for one errand, one Run restyled alone, stats' own look, and checking what a page will look like (5 KB)
- [example-plot-any-files](stable/examples/plot-any-files.md): pages from YODA or ROOT files Heimdall did not make: one command with overlay, or a hand-written plot.toml in any folder, with labels, data, a ratio, sets and statistics (6 KB)
- [example-rank](stable/examples/rank.md): which point fits the data best: what is measured, the leaderboard and its record, weighting observables, marginals and a baseline, a report to hand round (6 KB)
- [example-scale](stable/examples/scale.md): a sweep at ten million events a point: Rivet copies, points at once, a point cut into shards with a spare, seeds merged as replicas; what each costs and changes (7 KB)
- [example-slurm](stable/examples/slurm.md): a study on a Slurm cluster with a native stack, start to end: machine and work dir settings, the probe, the dry run, submitting, following, stopping, results home (8 KB)
- [example-sweep](stable/examples/sweep.md): a whole parameter sweep against data, from an empty work dir to pages, numbers and a leaderboard: the file, the commands, what you get (8 KB)
