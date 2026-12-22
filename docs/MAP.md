# Map

Generated: `heimdall utils build --framework docs`. One line a page: what it holds, its size.
`⟵ live:` a live doc changes that page, and wins until crystallised (see `work`).

## rules

- [code](rules/code.md): how code here is written; rules that hold across modules and are not visible from one file (3 KB)
- [invariants](rules/invariants.md): what must never happen in this repo and on this machine, and why; read before acting (3 KB)
- [work](rules/work.md): where work in progress lives; the pipeline from audit or spec to a closed round; the live-doc format; the crystallise protocol (9 KB)
- [writing](rules/writing.md): how a page is written, where a fact belongs, how anything cites anything (3 KB)

## client

- [context](client/CONTEXT.md): what an AI working in a work dir needs first; heimdall utils context prints it (14 KB)

## reference

- [colormaps](reference/colormaps.md): every colour map heat.map, curves.colormap, [stats] landscape_map and [report] take, by source (2 KB)
- [commands](reference/commands.md): every heimdall command and its arguments (24 KB)
- [documents-keys](reference/documents.md): every key of a document preset, a section preset, a block, a recipe and [layout] (7 KB)
- [files](reference/files.md): every table and key of a work dir's heimdall.toml and a machine's machine.toml: type, default, values, effect, which wins (11 KB)
- [keys](reference/keys.md): every setting in one line each, for grep: key, type, default (16 KB)

## reference/settings

- [settings-cluster](reference/settings/cluster.md): every key of [slurm], for running a job on Slurm (9 KB)
- [settings-errand](reference/settings/errand.md): every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect (34 KB)
- [settings-plot](reference/settings/plot.md): every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect (50 KB)
- [settings-report](reference/settings/report.md): every key of a report's recipe: [report] and [[report.section]] (9 KB)
- [settings-stack](reference/settings/stack.md): every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them (7 KB)
- [settings-stats-look](reference/settings/stats-look.md): every look key of stats' drawings (the views, landscapes, duets, the summary), nested as the file nests them (18 KB)
- [settings-style](reference/settings/style.md): every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them (22 KB)
- [settings-tools](reference/settings/tools.md): every key of a [tools.<name>] table, and each standard tool's own options (6 KB)

## reference

- [stats-views](reference/views.md): every stats view: the question it answers, what it reads and draws, when and where it is drawn (6 KB)

## stable/start

- [everyday](stable/start/everyday.md): the everyday commands and what to write for the common needs, on one page (6 KB) ⟵ live: live-overhaul-cli, live-overhaul-running
- [first-run](stable/start/first-run.md): a first run from a new work dir to drawn pages, what to look at, and how a job behaves on a terminal (4 KB) ⟵ live: live-overhaul-running
- [model](stable/start/model.md): what Heimdall is, how a run works, the core vocabulary, and the three places files live (5 KB) ⟵ live: live-overhaul-moved, live-overhaul-records

## stable/guide

- [chains](stable/guide/chains.md): chains of tools: file chains, other generators, comparing generators and setups, stages made once (5 KB) ⟵ live: live-overhaul-moved
- [errand-file](stable/guide/errand-file.md): an errand file's anatomy, a complete example, which value wins, imports and starting a new assignment (11 KB) ⟵ live: live-overhaul-old-runs
- [guide-failures](stable/guide/failures.md): what to do when a point fails, and what each common refusal means (4 KB) ⟵ live: live-overhaul-running
- [housekeeping](stable/guide/housekeeping.md): check, status, clean, reproduce, diff, archiving an assignment and reinstating it, and pinning which stack a study was made with (4 KB) ⟵ live: live-overhaul-readers, live-overhaul-records
- [metrics](stable/guide/metrics.md): the metrics a stat set's rows hold: their categories and polarities, those scored by default, opting in, thresholds, edges (2 KB) ⟵ live: live-overhaul-moved
- [outputs](stable/guide/outputs.md): what a run writes and where: records, results, reports, cache; what is kept; what may be deleted; reading results from Python (10 KB) ⟵ live: live-overhaul-readers, live-overhaul-records
- [overlay](stable/guide/overlay.md): heimdall u-res overlay: any YODA or ROOT files on one page, with no errand file (2 KB) ⟵ live: live-overhaul-moved
- [paths](stable/guide/paths.md): how a path in an errand file resolves, how a Run's folder is named, and every placeholder (7 KB) ⟵ live: live-overhaul-moved
- [plots-across](stable/guide/plots-across.md): the Runs of an errand on one page: [plot.across], @events, @mark, [from], prefer and ignore (4 KB) ⟵ live: live-overhaul-moved
- [plots-curves](stable/guide/plots-curves.md): curves' labels and looks, per quantity value, per tag across Runs, bands, fills and stacks, pads and fits, labels on the frame (6 KB) ⟵ live: live-overhaul-moved
- [plots-data](stable/guide/plots-data.md): reference data on pages, why the map is explicit, ratio pads, and the files plot reads: YODA, tables, HEPData, ROOT (6 KB) ⟵ live: live-overhaul-moved
- [plots-figures](stable/guide/plots-figures.md): figure classes and what each builds, a stat set's view copied among a plot set's pages, types, and how a figure inherits [plot] (6 KB) ⟵ live: live-overhaul-moved
- [plots-sets](stable/guide/plots-sets.md): pages of chosen points: the totality set, named sets with page axes and curve groups, where, a list of pages, derived axes, looks, short forms, split (11 KB) ⟵ live: live-draw-default-totality
- [plots-statistics](stable/guide/plots-statistics.md): a Run's numbers: observables, lenses and references, the measurement store, stat sets, when they are measured, statistics.csv and its sidecar, the analyses, the views, the metrics (12 KB) ⟵ live: live-overhaul-moved
- [plots-style](stable/guide/plots-style.md): how a page's look is layered and checked, a style file, axes, ticks and grids, the legend, colour by value and colour maps, stats' own look, and seeing the merged style (12 KB) ⟵ live: live-overhaul-moved
- [plots-summary](stable/guide/plots-summary.md): a set's summary, summary.html and .pdf, a documents preset: its parts, its recipe in [stats.summary], typesetting by latexmk, without TeX; the explorer beside it (9 KB) ⟵ live: live-overhaul-moved
- [plots](stable/guide/plots.md): how a run's pages get made, and how to get the ones you want; objects, figures, pages, batches and sets; turning plots off; a point's products; drawing elsewhere (12 KB) ⟵ live: live-overhaul-decisions-64
- [programs](stable/guide/programs.md): your own programs in a chain: a module, an integrated program, an exec tool, a tool folder of your own (4 KB) ⟵ live: live-overhaul-moved
- [rank](stable/guide/rank.md): heimdall u-res rank: a measured set's leaderboard, marginals and baseline at the terminal, a Run's tables read back, --within and --analysis, --json (3 KB) ⟵ live: live-overhaul-moved
- [ranking](stable/guide/ranking.md): the Grand Ranking: how a stat set's statistics.csv becomes each point's loss and rank: the chain, weights, coverage, gates, strata, marginals, baseline, the method record (12 KB) ⟵ live: live-overhaul-moved
- [reports](stable/guide/reports.md): heimdall u-res report: an A4 report of Runs' pages and numbers, the documents engine's report preset; recipes, sections, what it draws for itself, where it is built, its look (10 KB) ⟵ live: live-overhaul-moved
- [scale](stable/guide/scale.md): making a study bigger: copies of a tool, several points at once and their cores, shards and combine, the points library, seeds, several event counts (9 KB) ⟵ live: live-overhaul-cli, live-overhaul-old-runs, live-overhaul-spares
- [sites](stable/guide/sites.md): running from this machine on another: a site and its profiles, the twin work dir, site init|send|do, run --on, retrieve and the inbox, reading <site>:A/E/R in place, unify (4 KB) ⟵ live: live-overhaul-readers, live-overhaul-slurm
- [slurm](stable/guide/slurm.md): a configuration on Slurm: run --with slurm, [slurm], the pre job, workers and the finish job, the mix, partitions, a submission in heimdall runs, its logs, the sync to a client (9 KB) ⟵ live: live-overhaul-decisions-66, live-overhaul-decisions-67, live-overhaul-handover, live-overhaul-slurm
- [sweeps](stable/guide/sweeps.md): recipes for points: the points expression (products and sums), value specs and bundles, fixed values, native keys, analysis options, several configurations (7 KB) ⟵ live: live-overhaul-running
- [validation](stable/guide/validation.md): every rule checked at plan time, C1–C14, with an example message (5 KB) ⟵ live: live-overhaul-records
- [watching](stable/guide/watching.md): looking before running, subsets, reruns, following a job, and a Run's record as a config (7 KB) ⟵ live: live-overhaul-app, live-overhaul-decisions-67, live-overhaul-handover, live-overhaul-running

## stable/tools

- [tools-delphes](stable/tools/delphes.md): the delphes tool: it reads a file, never a FIFO; its card and count check (1 KB) ⟵ live: live-overhaul-moved
- [tools-exec](stable/tools/exec.md): the exec tool: any executable; heimdallkit; turning a program into a tool folder of your own (1 KB) ⟵ live: live-overhaul-moved
- [tools-hadd](stable/tools/hadd.md): the hadd tool: ROOT's hadd, a merger; Delphes's shard handler and its copies' merge (1 KB) ⟵ live: live-overhaul-moved
- [tools-herwig](stable/tools/herwig.md): the herwig tool: read and run, beams in Herwig's slots, its four PDF objects, the repository (2 KB) ⟵ live: live-overhaul-moved
- [tools-madgraph](stable/tools/madgraph.md): the madgraph tool: proc card, launch script, the cached process directory, showering its LHE (1 KB) ⟵ live: live-overhaul-moved
- [tools-merge](stable/tools/merge.md): the merge tool: rivet-merge, a merger: in post, combine, Rivet's shards and copies, and a set's merge (1 KB) ⟵ live: live-overhaul-moved
- [tools-module](stable/tools/module.md): the module tool: running a Module.hh program; its config, counts and integrated programs (1 KB) ⟵ live: live-overhaul-moved
- [tools-overview](stable/tools/overview.md): the standard tools at a glance; tools, packages and libraries; what is not a tool (4 KB) ⟵ live: live-overhaul-moved
- [tools-plotmerge](stable/tools/plotmerge.md): the plotmerge tool: the sweep in one file, as a copy elsewhere or a YODA version (1 KB) ⟵ live: live-overhaul-moved
- [tools-pythia](stable/tools/pythia.md): the pythia tool and App_Pythia: its card, what the runner owns, dealing events, the sidecar, what running it taught us (5 KB) ⟵ live: live-overhaul-moved
- [tools-rivet](stable/tools/rivet.md): the rivet tool: analyses, options and flags, copies and how many, its shards' merge modes, counts; what running it taught us (4 KB) ⟵ live: live-overhaul-moved
- [tools-rt2yd](stable/tools/rt2yd.md): the rt2yd tool: a ROOT file as a YODA file, so a chain ending in ROOT gives a point plot reads (1 KB) ⟵ live: live-overhaul-moved
- [tools-sherpa](stable/tools/sherpa.md): the sherpa tool: YAML cards, what the plan owns, the cached integration, progress, several Sherpas for one curve (3 KB) ⟵ live: live-overhaul-cli
- [tools-whizard](stable/tools/whizard.md): the whizard tool: SINDARIN point cards, beams by name, what the plan owns, its limits (2 KB) ⟵ live: live-overhaul-moved
- [tools-yd2rt](stable/tools/yd2rt.md): the yd2rt tool and App_yd2rt: YODA to ROOT, merging a sweep into one file (1 KB) ⟵ live: live-overhaul-moved

## stable/setup

- [base](stable/setup/base.md): the conda base: what it holds, what stays the OS's, updating it, and base=system (3 KB) ⟵ live: live-overhaul-decisions-66, live-overhaul-moved, live-overhaul
- [build-fixes-generators](stable/setup/build-fixes-generators.md): why the generator recipes are written as they are: each problem a build hit and what is done about it (7 KB) ⟵ live: live-overhaul-moved, live-recipes-layout
- [build-fixes-mac](stable/setup/build-fixes-mac.md): why the recipes build as they do on a Mac: each problem the arm64 build on the conda base hit, and what is done (6 KB) ⟵ live: live-overhaul-moved
- [build-fixes](stable/setup/build-fixes.md): why the core recipes are written as they are: each problem a build hit and what is done about it (7 KB) ⟵ live: live-overhaul-moved
- [cluster](stable/setup/cluster.md): Heimdall on a Slurm cluster without sudo: an image or a user-space build, a machine's role, the bootstrap, where a site's lines go, the probe, filesystems, what has been proven (9 KB) ⟵ live: live-overhaul-slurm
- [environment](stable/setup/environment.md): gjallarhorn, the shell's environment, heimdall utils build, bifrost, recognised work dirs, every environment variable (6 KB) ⟵ live: live-overhaul-moved
- [fresh-machine](stable/setup/fresh-machine.md): from a clone to a working Heimdall on a new machine: what you need, the build, a first work dir, the checks (4 KB) ⟵ live: live-recipes-layout
- [images](stable/setup/images.md): Heimdall and Himinbjorg as one Apptainer image: building, using, its shim on a site, the binds and the relay, a checkout over it, what it can and cannot do (6 KB) ⟵ live: live-overhaul-slurm
- [platforms](stable/setup/platforms.md): what differs on Ubuntu and on macOS; what is proven and what is not (2 KB) ⟵ live: live-overhaul-moved
- [recipe-format](stable/setup/recipe-format.md): a recipe's keys, its releases and when blocks, the placeholders; where recipes live and how a machine adds its own (9 KB) ⟵ live: live-recipes-layout
- [stack](stable/setup/stack.md): how build_stack.py builds the stack: settings and their layers, cores, resuming, downloads, adding a package, what each package is (9 KB) ⟵ live: live-recipes-layout
- [toolkits](stable/setup/toolkits.md): which set of packages to build: every toolkit, writing your own, isolated stacks, ready-made from conda-forge (4 KB) ⟵ live: live-overhaul-moved
- [updates](stable/setup/updates.md): keeping a cluster site current: Heimdall's code and Himinbjorg's stack (newer tools, new tools), on a native site and on an image site (6 KB) ⟵ live: live-overhaul-slurm
- [verify](stable/setup/verify.md): how to check a new or changed machine: doctor, the support matrix, the tests, and comparing physics against a kept point (2 KB) ⟵ live: live-overhaul-app, live-overhaul-cli, live-overhaul-decisions-63, live-overhaul-decisions-64, live-overhaul-decisions-65, live-overhaul-decisions, live-overhaul-readers, live-overhaul-slurm, live-overhaul, live-recipes-layout

## stable/internals

- [build](stable/internals/build.md): make, heimdall utils build, the rules, // requires:, the flag cache, and what rebuilds what (5 KB) ⟵ live: live-overhaul-moved
- [caches](stable/internals/caches.md): the prepare cache: what it keeps, its key, what counts as a hit; the card checks' answers (2 KB) ⟵ live: live-overhaul-moved
- [connections](stable/internals/connections.md): how tools connect: FIFOs, files, products, the rules checked at plan time, the context file, a tool's copies (4 KB) ⟵ live: live-overhaul-moved
- [cxx-kits](stable/internals/cxx-kits.md): writing C++ here: the files and what each links, Module.hh, integrated programs, Status.hh and the status protocol, heimdallkit (7 KB) ⟵ live: live-overhaul-moved, live-recipes-layout
- [data-model](stable/internals/data-model.md): the runner's types, which module owns each, and what each holds (5 KB) ⟵ live: live-overhaul-records
- [docs-system](stable/internals/docs-system.md): how the docs are generated and checked; the page model, the map, the drift report, the site (3 KB) ⟵ live: live-overhaul-moved
- [documents](stable/internals/documents.md): the documents engine inside: one tree from TOML presets, blocks, recipes, layout, prose; the TeX project, latexmk, Heimdall's TeX Live; the web shell, heimdall.js (9 KB) ⟵ live: live-overhaul-moved
- [engine](stable/internals/engine.md): the plot engine inside: a page's numbers from its YODA inputs, in Paint's order; its files, its loading, heat maps; what is load-bearing (6 KB) ⟵ live: live-overhaul-moved
- [events](stable/internals/events.md): how a tool's status reaches the views: pipes, filter rules, digests, the event stream and its listeners (11 KB) ⟵ live: live-overhaul-records
- [extending](stable/internals/extending.md): how to add a standard tool, a metric or a figure class, and what each must touch (4 KB) ⟵ live: live-overhaul-moved
- [failures](stable/internals/failures.md): how a chain of processes fails and how each way is handled; attribution; exit codes (2 KB) ⟵ live: live-overhaul-running
- [identity](stable/internals/identity.md): what a point's identity hashes, how seeds follow from it, what skips a point and what reruns it; the library key; a Run's baseline, which is no identity (9 KB) ⟵ live: live-overhaul-records
- [layout](stable/internals/layout.md): Heimdall's folders, Himinbjorg's and a work dir's; what is in git; how the roots are found; where a run's files go (6 KB) ⟵ live: live-overhaul-moved, live-overhaul
- [live-runs](stable/internals/live-runs.md): a run as a worker and a client; a plot job; signals and pausing; the run registry, an entry, its state and its stage as values (11 KB) ⟵ live: live-overhaul-running
- [plot-backends](stable/internals/plot-backends.md): how matplotlib draws every page from the engine's numbers and one style: its figures and layers, pads, sweeps, fits, the working twin; jobs, same bytes for the same page, failures (4 KB) ⟵ live: live-overhaul-moved
- [plot-stage](stable/internals/plot-stage.md): the plot stage inside: members and their inputs, page documents and batches, the numbers a page reads from its stat set, drawing as jobs, its lock and steps (10 KB) ⟵ live: live-overhaul-moved, live-overhaul-records
- [provenance](stable/internals/provenance.md): what a run records and where: provenance.json, attempts.jsonl, points.json, mark, identity.json (9 KB) ⟵ live: live-overhaul-records
- [run-control](stable/internals/run-control.md): a run's control: a worker manages its phases as child processes, relayed and carried; points.lock orders them; a lost run resumed; asks down; a Slurm stop clean first (6 KB) ⟵ live: live-overhaul-running
- [run-flow](stable/internals/run-flow.md): a run from command to pages: configuration then execution, planning, which Run, one point, scopes, points and shards at once, several runs, merged points, where each check lives (12 KB) ⟵ live: live-overhaul-running
- [run-queue](stable/internals/run-queue.md): a run queued to another waits in its queue, last or first; a sweep of runs is such a queue; dispatch, cancel, prioritise, hold, and a queue lost to a reboot (12 KB) ⟵ live: live-overhaul-running
- [run-tree](stable/internals/run-tree.md): a run as a tree of state: its launch, a job's state.json and account, a point's live.json and lock holder; a launch read from its state, watched, its jobs in trouble (8 KB) ⟵ live: live-overhaul-old-runs, live-overhaul-records
- [runner](stable/internals/runner.md): the runner's modules and ranks, what each owns, what plugins may import (12 KB) ⟵ live: live-overhaul-app, live-overhaul-cli, live-overhaul-decisions-63, live-overhaul-decisions-64, live-overhaul-decisions-65, live-overhaul-decisions-66, live-overhaul-decisions-67, live-overhaul-decisions, live-overhaul-handover, live-overhaul-readers, live-overhaul-slurm, live-overhaul
- [runs-listing](stable/internals/runs-listing.md): heimdall runs: the current list and the history lists, a run's block, its colours and its end; a run's name by its form; resuming, running again, changing its points while it runs (11 KB) ⟵ live: live-overhaul-old-runs
- [stages](stable/internals/stages.md): a job's seven stages, walked in order, each a unit with one outcome; which a job runs; what a points-only run writes (3 KB) ⟵ live: live-overhaul-running
- [testing](stable/internals/testing.md): the test suites, how they isolate themselves, the gates, and what holds the docs (7 KB) ⟵ live: live-overhaul-moved
- [tool-contract](stable/internals/tool-contract.md): what a tool folder holds, the search path, every tool.toml section and key, render.py, providers, and what the runner does per point (12 KB) ⟵ live: live-overhaul-moved
- [views](stable/internals/views.md): the views of a run's event stream: one reducer and a renderer, the same in the run, in heimdall runs -w and over a journal (4 KB) ⟵ live: live-overhaul-app, live-overhaul-running

## stable/design

- [concepts](stable/design/concepts.md): the ideas under Heimdall, away from its keys: a study as points in a space, identity as memory, a page as an argument, a loss as a verdict, a look as layers (10 KB)

## stable/design/decisions

- [decisions-architecture](stable/design/decisions/architecture.md): why Heimdall is shaped as it is: processes, one flat runner, no libraries, where things live (6 KB)
- [decisions-chain](stable/design/decisions/chain.md): why tools connect and run as they do: FIFOs, stages, shards, context files, tool folders (3 KB)
- [decisions-cluster](stable/design/decisions/cluster.md): why Heimdall runs on a Slurm cluster and on other sites as it does: a machine's role, submissions and workers, the probe, sync to a client, twins, the image route (7 KB)
- [decisions-drawing](stable/design/decisions/drawing.md): why pages are drawn as they are: the backends there were, Paint and its retirement, one drawer and one style, the engine's port (11 KB)
- [decisions-errand-file](stable/design/decisions/errand-file.md): why an errand file is read as it is: forms, imports, vars, defaults, paths (9 KB)
- [decisions-identity](stable/design/decisions/identity.md): why identity, seeds and skipping work as they do (5 KB)
- [decisions-plots](stable/design/decisions/plots.md): why plots and figures work as they do: labels, sets, figures, plot documents, looks, the plot command (the drawer: decisions-drawing) (11 KB)
- [decisions-quantities](stable/design/decisions/quantities.md): why sweeps, quantities and points work as they do (2 KB)
- [decisions-reports](stable/design/decisions/reports.md): why heimdall u-res report and the documents engine work as they do: one tree, two renderers, latexmk, the one shell (4 KB)
- [decisions-run](stable/design/decisions/run.md): why a run plans and records as it does: records, logs, serials, stages, the command line (12 KB)
- [decisions-stack](stable/design/decisions/stack.md): why the stack is built as it is: recipes, toolkits, the conda base, Himinbjorg, images, the cluster (4 KB)
- [decisions-stat-sets](stable/design/decisions/stat-sets.md): why statistics are measured once and drawn as views: the stamps, stat sets apart from plot sets, the ensemble, the ranking chain, analyses, forms and views (8 KB)
- [decisions-statistics](stable/design/decisions/statistics.md): why the statistics and the ranking work as they do: what is measured, the summary, the loss, gates, marginals, the method record (11 KB)
- [decisions-watching](stable/design/decisions/watching.md): why a run is shown and followed as it is: views, the event stream, the registry, workers, queues, pausing and stopping (10 KB)

## stable/design

- [glossary](stable/design/glossary.md): Heimdall's words beyond the model's core vocabulary; the core ones are in the model page (8 KB)
- [history](stable/design/history.md): where Heimdall came from, in a dozen lines (1 KB)
- [principles](stable/design/principles.md): the principles behind Heimdall's shape, each with what it buys and what it costs (4 KB)
- [refused](stable/design/refused.md): what Heimdall deliberately does not do, and why (1 KB)

## live

- [live-draw-default-totality](live/draw-default-totality.md): omitting draw defaults to totality only, with a log note when other sets exist (1 KB)
- [live-overhaul-app](live/overhaul-app.md): the watcher and the app: what it reads, how it shows numbers, its asks (5 KB)
- [live-overhaul-cli](live/overhaul-cli.md): the command line: its one tree, the carried, renamed and refused flags, how a launch starts, and what ships beside it (8 KB)
- [live-overhaul-decisions-63](live/overhaul-decisions-63.md): the overhaul's decisions made by round 63's implementer (Slurm, the watcher and the app), accepted by the developer (4 KB)
- [live-overhaul-decisions-64](live/overhaul-decisions-64.md): the overhaul's decisions made by round 64's implementer (plots, the late stages, the readers, the drills), accepted by the developer (5 KB)
- [live-overhaul-decisions-65](live/overhaul-decisions-65.md): the command and cutover decisions made in round 65 (2 KB)
- [live-overhaul-decisions-66](live/overhaul-decisions-66.md): the decisions made in round 66 (chains, sync, spares, foremen given up, migration, the base, the image, the clusters) (4 KB)
- [live-overhaul-decisions-67](live/overhaul-decisions-67.md): the decisions made in round 67 (the overseer's handover at its time limit, what a leaving foreman holds) (2 KB)
- [live-overhaul-decisions](live/overhaul-decisions.md): the overhaul's decisions made by its rounds' implementers (rounds 61-62), accepted 2026-12-20, and the developer's own since (10 KB)
- [live-overhaul-handover](live/overhaul-handover.md): the overseer's own time limit on Slurm: it submits its script again and leaves, the next one goes on; what the readers say meanwhile (3 KB)
- [live-overhaul-moved](live/overhaul-moved.md): where the code, schemas, tools and tests a stable page names are now; the pages here hold but for those paths (3 KB)
- [live-overhaul-old-runs](live/overhaul-old-runs.md): what of a work dir made before the overhaul the new tree refuses, and how each is changed (3 KB)
- [live-overhaul-readers](live/overhaul-readers.md): the commands that read a Run or work on its records, what they read, and what changed from Heimdall 2's (3 KB)
- [live-overhaul-records](live/overhaul-records.md): a Run's folder, logs, events and records after the overhaul, and which settings of theirs nothing reads (5 KB)
- [live-overhaul-running](live/overhaul-running.md): running, watching, stopping and stages after the overhaul: what replaces the worker, its phases, the run queue and the live view (6 KB)
- [live-overhaul-slurm](live/overhaul-slurm.md): a launch on Slurm: the job scripts, what the overseer submits, CurveZMQ over TCP, a lost foreman, walltime, sync, a site and an image (11 KB)
- [live-overhaul-spares](live/overhaul-spares.md): a point's spare shards wait until nothing else is ready, and step in for a shard that fails for good (1 KB)
- [live-overhaul](live/overhaul.md): Heimdall 3, the tree in framework/ and tests/: its staff, a launch from start to end, its settings; where each part is told (11 KB)
- [live-recipes-layout](live/recipes-layout.md): recipes/ reorganised (round 61 P11): the engine in recipes/engine/, the shared TOML in recipes/config/, each recipe in recipes/packages/<pkg>/recipe.toml (2 KB)

## stable/examples

- [example-image](stable/examples/image.md): an Apptainer image of Heimdall and its stack, start to end: making it, running in it here, putting it on a cluster with its shim, driving that site, updating it (6 KB) ⟵ live: live-overhaul-slurm
- [example-looks](stable/examples/looks.md): pages for a paper or a talk: the house look for every study, a style file for one errand, one Run restyled alone, stats' own look, and checking what a page will look like (5 KB) ⟵ live: live-overhaul-moved
- [example-plot-any-files](stable/examples/plot-any-files.md): pages from YODA or ROOT files Heimdall did not make: one command with overlay, or a hand-written plot.toml in any folder, with labels, data, a ratio, sets and statistics (6 KB) ⟵ live: live-overhaul-moved
- [example-rank](stable/examples/rank.md): which point fits the data best: what is measured, the leaderboard and its record, weighting observables, marginals and a baseline, a report to hand round (6 KB) ⟵ live: live-overhaul-moved
- [example-scale](stable/examples/scale.md): a sweep at ten million events a point: Rivet copies, points at once, a point cut into shards with a spare, seeds merged as replicas; what each costs and changes (7 KB) ⟵ live: live-overhaul-cli
- [example-slurm](stable/examples/slurm.md): a study on a Slurm cluster with a native stack, start to end: machine and work dir settings, the probe, the dry run, submitting, following, stopping, results home (8 KB) ⟵ live: live-overhaul-slurm
- [example-sweep](stable/examples/sweep.md): a whole parameter sweep against data, from an empty work dir to pages, numbers and a leaderboard: the file, the commands, what you get (8 KB) ⟵ live: live-overhaul-moved, live-overhaul-running
