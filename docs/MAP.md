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
- [commands](reference/commands.md): every heimdall command and its arguments (30 KB) ⟵ live: live-formats
- [documents-keys](reference/documents.md): every key of a document preset, a section preset, a block, a recipe and [layout] (7 KB)
- [keys](reference/keys.md): every setting in one line each, for grep: key, type, default (15 KB)

## reference/settings

- [settings-cluster](reference/settings/cluster.md): every key of [slurm] (once [cluster]), for running a job on Slurm (8 KB)
- [settings-errand](reference/settings/errand.md): every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect (33 KB)
- [settings-plot](reference/settings/plot.md): every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect (50 KB) ⟵ live: live-documents-tex, live-documents, live-stats-folders
- [settings-report](reference/settings/report.md): every key of a report's recipe: [report] and [[report.section]] (9 KB) ⟵ live: live-stats-folders
- [settings-stack](reference/settings/stack.md): every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them (7 KB)
- [settings-style](reference/settings/style.md): every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them (22 KB)
- [settings-tools](reference/settings/tools.md): every key of a [tools.<name>] table, and each standard tool's own options (6 KB)

## reference

- [stats-views](reference/views.md): every stats view: the question it answers, what it reads and draws, when and where it is drawn (5 KB) ⟵ live: live-duet-contour, live-view-layout

## stable/start

- [everyday](stable/start/everyday.md): the everyday commands and what to write for the common needs, on one page (6 KB)
- [first-run](stable/start/first-run.md): a first run from a new work dir to drawn pages, what to look at, and how a job behaves on a terminal (4 KB)
- [model](stable/start/model.md): what Heimdall is, how a run works, the core vocabulary, and the three places files live (5 KB)

## stable/guide

- [chains](stable/guide/chains.md): chains of tools: file chains, other generators, comparing generators and setups, stages made once (5 KB)
- [errand-file](stable/guide/errand-file.md): an errand file's anatomy, a complete example, which value wins, imports and starting a new assignment (11 KB)
- [guide-failures](stable/guide/failures.md): what to do when a point fails, and what each common refusal means (4 KB)
- [housekeeping](stable/guide/housekeeping.md): check, status, clean, reproduce, diff, archiving an assignment and reinstating it, and pinning which stack a study was made with (4 KB) ⟵ live: live-issues-59, live-stats-folders
- [metrics](stable/guide/metrics.md): the metrics a stat set's rows hold: their categories and polarities, those scored by default, opting in, thresholds, edges (2 KB)
- [outputs](stable/guide/outputs.md): what a run writes and where: records, results, reports, cache; what is kept; what may be deleted (8 KB) ⟵ live: live-documents-tex, live-documents-web, live-documents, live-stats-folders
- [overlay](stable/guide/overlay.md): heimdall u-res overlay: any YODA or ROOT files on one page, with no errand file (2 KB)
- [paths](stable/guide/paths.md): how a path in an errand file resolves, how a Run's folder is named, and every placeholder (7 KB)
- [plots-across](stable/guide/plots-across.md): the Runs of an errand on one page: [plot.across], @events, @mark, [from], prefer and ignore (4 KB) ⟵ live: live-issues-59
- [plots-curves](stable/guide/plots-curves.md): curves' labels and looks, per quantity value, per tag across Runs, bands, fills and stacks, pads and fits, labels on the frame (6 KB)
- [plots-data](stable/guide/plots-data.md): reference data on pages, why the map is explicit, and ratio pads (2 KB) ⟵ live: live-formats
- [plots-figures](stable/guide/plots-figures.md): figure classes and what each builds, a stat set's view copied among a plot set's pages, types, and how a figure inherits [plot] (6 KB) ⟵ live: live-stats-folders
- [plots-sets](stable/guide/plots-sets.md): pages of chosen points: the totality set, named sets with page axes and curve groups, where, a list of pages, derived axes, looks, short forms, split (11 KB)
- [plots-statistics](stable/guide/plots-statistics.md): a Run's numbers: observables, lenses and references, the measurement store, stat sets, when they are measured, statistics.csv and its sidecar, the analyses, the views, the metrics (12 KB) ⟵ live: live-documents-web, live-documents, live-stats-folders
- [plots-style](stable/guide/plots-style.md): how a page's look is layered and checked, a style file, axes, ticks and grids, the legend, colour by value and colour maps, stats' own look, and seeing the merged style (11 KB) ⟵ live: live-view-layout
- [plots-summary](stable/guide/plots-summary.md): a set's summary: summary.pdf typeset by pdflatex, summary.html, its questions and sections, its look and density, its words, and what happens without TeX (8 KB) ⟵ live: live-documents-tex, live-documents, live-stats-folders
- [plots](stable/guide/plots.md): how a run's pages get made, and how to get the ones you want; objects, figures, pages, batches and sets; turning plots off; a point's products; drawing elsewhere (12 KB) ⟵ live: live-formats, live-issues-59, live-stats-folders
- [programs](stable/guide/programs.md): your own programs in a chain: a module, an integrated program, an exec tool, a tool folder of your own (4 KB)
- [rank](stable/guide/rank.md): heimdall u-res rank: a measured set's leaderboard, marginals and baseline at the terminal, a Run's tables read back, --within and --analysis, --json (2 KB) ⟵ live: live-issues-59
- [ranking](stable/guide/ranking.md): the Grand Ranking: how a stat set's statistics.csv becomes each point's loss and rank: the chain, weights, coverage, gates, strata, marginals, baseline, the method record (11 KB)
- [reports](stable/guide/reports.md): heimdall u-res report: an A4 report of Runs' pages and numbers; recipes, sections, what it draws for itself, where it is built (9 KB) ⟵ live: live-documents-tex, live-documents-web, live-documents
- [results-python](stable/guide/results-python.md): reading a run's results from Python, for notebooks and statistics tools (1 KB)
- [scale](stable/guide/scale.md): making a study bigger: copies of a tool, several points at once and their cores, shards and combine, the points library, seeds, several event counts (8 KB) ⟵ live: live-spare-shards
- [sites](stable/guide/sites.md): running from this machine on another: a site and its profiles, the twin work dir, site init|send|do, run --on, retrieve and the inbox, reading <site>:A/E/R in place, unify (4 KB)
- [slurm](stable/guide/slurm.md): a configuration on Slurm: run --with slurm, [slurm], the pre job, workers and the finish job, the mix, partitions, a submission in heimdall runs, its logs, the sync to a client (7 KB) ⟵ live: live-issues-59, live-spare-shards
- [sweeps](stable/guide/sweeps.md): recipes for points: the points expression (products and sums), value specs and bundles, fixed values, native keys, analysis options, several configurations (7 KB)
- [validation](stable/guide/validation.md): every rule checked at plan time, C1–C14, with an example message (5 KB)
- [watching](stable/guide/watching.md): looking before running, subsets, reruns, following a job, and a Run's record as a config (7 KB)

## stable/tools

- [tools-delphes](stable/tools/delphes.md): the delphes tool: it reads a file, never a FIFO; its card and count check (1 KB)
- [tools-exec](stable/tools/exec.md): the exec tool: any executable; heimdallkit; turning a program into a tool folder of your own (1 KB)
- [tools-hadd](stable/tools/hadd.md): the hadd tool: ROOT's hadd, a merger; Delphes's shard handler and its copies' merge (1 KB)
- [tools-herwig](stable/tools/herwig.md): the herwig tool: read and run, beams in Herwig's slots, its four PDF objects, the repository (2 KB)
- [tools-madgraph](stable/tools/madgraph.md): the madgraph tool: proc card, launch script, the cached process directory, showering its LHE (1 KB)
- [tools-merge](stable/tools/merge.md): the merge tool: rivet-merge, a merger: in post, Rivet's shards and copies, and merged figures (1 KB)
- [tools-module](stable/tools/module.md): the module tool: running a Module.hh program; its config, counts and integrated programs (1 KB)
- [tools-overview](stable/tools/overview.md): the standard tools at a glance; tools, packages and libraries; what is not a tool (4 KB) ⟵ live: live-formats
- [tools-plotmerge](stable/tools/plotmerge.md): the plotmerge tool: the sweep in one file, as a copy elsewhere or a YODA version (0 KB)
- [tools-pythia](stable/tools/pythia.md): the pythia tool and App_Pythia: its card, what the runner owns, dealing events, the sidecar, what running it taught us (5 KB)
- [tools-rivet](stable/tools/rivet.md): the rivet tool: analyses, options and flags, copies and how many, its shards' merge modes, counts; what running it taught us (4 KB)
- [tools-rt2yd](stable/tools/rt2yd.md): the rt2yd tool: a ROOT file as a YODA file, so a chain ending in ROOT gives a point plot reads (1 KB)
- [tools-sherpa](stable/tools/sherpa.md): the sherpa tool: YAML cards, what the plan owns, the cached integration, progress, several Sherpas for one curve (3 KB)
- [tools-whizard](stable/tools/whizard.md): the whizard tool: SINDARIN point cards, beams by name, what the plan owns, its limits (2 KB)
- [tools-yd2rt](stable/tools/yd2rt.md): the yd2rt tool and App_yd2rt: YODA to ROOT, merging a sweep into one file (1 KB)

## stable/setup

- [base](stable/setup/base.md): the conda base: what it holds, what stays the OS's, updating it, and base=system (2 KB) ⟵ live: live-recipes
- [build-fixes-generators](stable/setup/build-fixes-generators.md): why the generator recipes are written as they are: each problem a build hit and what is done about it (7 KB) ⟵ live: live-recipes
- [build-fixes-mac](stable/setup/build-fixes-mac.md): why the recipes build as they do on a Mac: each problem the arm64 build on the conda base hit, and what is done (6 KB) ⟵ live: live-recipes
- [build-fixes](stable/setup/build-fixes.md): why the core recipes are written as they are: each problem a build hit and what is done about it (7 KB) ⟵ live: live-recipes
- [cluster](stable/setup/cluster.md): Heimdall on a Slurm cluster without sudo: an image or a user-space build, a machine's role, the bootstrap, where a site's lines go, the probe, filesystems, what has been proven (8 KB) ⟵ live: live-installer
- [environment](stable/setup/environment.md): gjallarhorn, the shell's environment, heimdall utils build, bifrost, recognised work dirs, every environment variable (6 KB) ⟵ live: live-installer, live-recipes
- [fresh-machine](stable/setup/fresh-machine.md): from a clone to a working Heimdall on a new machine: what you need, the build, a first work dir, the checks (3 KB) ⟵ live: live-documents-tex, live-documents, live-installer
- [images](stable/setup/images.md): Heimdall and Himinbjorg as one Apptainer image: building, using, its shim on a site, the binds and the relay, a checkout over it, what it can and cannot do (6 KB) ⟵ live: live-installer
- [platforms](stable/setup/platforms.md): what differs on Ubuntu and on macOS; what is proven and what is not (2 KB) ⟵ live: live-installer, live-recipes
- [recipe-format](stable/setup/recipe-format.md): a recipe's keys, its releases and when blocks, the placeholders; where recipes live and how a machine adds its own (8 KB) ⟵ live: live-recipes
- [stack](stable/setup/stack.md): how build_stack.py builds the stack: settings and their layers, cores, resuming, downloads, adding a package, what each package is (7 KB) ⟵ live: live-installer, live-rebuild-all, live-recipes
- [toolkits](stable/setup/toolkits.md): which set of packages to build: every toolkit, writing your own, isolated stacks, ready-made from conda-forge (4 KB) ⟵ live: live-recipes
- [updates](stable/setup/updates.md): keeping a cluster site current: Heimdall's code and Himinbjorg's stack (newer tools, new tools), on a native site and on an image site (6 KB) ⟵ live: live-installer
- [verify](stable/setup/verify.md): how to check a new or changed machine: doctor, the support matrix, the tests, and comparing physics against a kept point (2 KB)

## stable/internals

- [build](stable/internals/build.md): make, heimdall utils build, the rules, // requires:, the flag cache, and what rebuilds what (5 KB)
- [caches](stable/internals/caches.md): the prepare cache: what it keeps, its key, what counts as a hit; the card checks' answers (2 KB)
- [connections](stable/internals/connections.md): how tools connect: FIFOs, files, products, the rules checked at plan time, the context file, a tool's copies (3 KB)
- [cxx-kits](stable/internals/cxx-kits.md): writing C++ here: Module.hh, integrated programs, Status.hh and the status protocol, heimdallkit (6 KB)
- [data-model](stable/internals/data-model.md): the runner's types, which module owns each, and what each holds (5 KB)
- [docs-system](stable/internals/docs-system.md): how the docs are generated and checked; the page model, the map, the drift report, the site (2 KB) ⟵ live: live-documents
- [engine](stable/internals/engine.md): the plot engine inside: a page's numbers from its YODA inputs, in Paint's order; its files, its loading, heat maps; what is load-bearing (6 KB)
- [events](stable/internals/events.md): how a tool's status reaches the views: pipes, filter rules, digests, the event stream and its listeners (11 KB)
- [extending](stable/internals/extending.md): how to add a standard tool, a metric or a figure class, and what each must touch (4 KB)
- [failures](stable/internals/failures.md): how a chain of processes fails and how each way is handled; attribution; exit codes (2 KB)
- [identity](stable/internals/identity.md): what a point's identity hashes, how seeds follow from it, what skips a point and what reruns it; the library key; a Run's baseline, which is no identity (9 KB) ⟵ live: live-spare-shards
- [layout](stable/internals/layout.md): Heimdall's folders, Himinbjorg's and a work dir's; what is in git; how the roots are found; where a run's files go (6 KB) ⟵ live: live-installer
- [live-runs](stable/internals/live-runs.md): a run as a worker and a client; a plot job; signals and pausing; the run registry, an entry, its state and its stage as values (11 KB)
- [plot-backends](stable/internals/plot-backends.md): how matplotlib draws every page from the engine's numbers and one style: its figures and layers, pads, sweeps, fits, the working twin; jobs, same bytes for the same page, failures (4 KB)
- [plot-stage](stable/internals/plot-stage.md): the plot stage inside: members and their inputs, page documents and batches, the numbers a page reads from its stat set, drawing as jobs, its lock and steps (10 KB)
- [provenance](stable/internals/provenance.md): what a run records and where: provenance.json, attempts.jsonl, points.json, mark, identity.json (9 KB)
- [run-flow](stable/internals/run-flow.md): a run from command to pages: configuration then execution, planning, which Run, one point, scopes, points and shards at once, several runs, merged points, where each check lives (12 KB) ⟵ live: live-spare-shards
- [run-queue](stable/internals/run-queue.md): a run queued to another waits in its queue, last or first; a sweep of runs is such a queue; dispatch, cancel, prioritise, hold, and a queue lost to a reboot (12 KB)
- [runner](stable/internals/runner.md): the runner's modules and ranks, what each owns, what plugins may import; the C++ files and what each links (12 KB) ⟵ live: live-formats
- [runs-listing](stable/internals/runs-listing.md): heimdall runs: the current list and the history lists, a run's block, its colours and its end; a run's name by its form; resuming, running again, changing its points while it runs (11 KB)
- [stages](stable/internals/stages.md): a job's seven stages, walked in order, each a unit with one outcome; which a job runs; what a points-only run writes (2 KB)
- [testing](stable/internals/testing.md): the test suites, how they isolate themselves, the gates, and what holds the docs (7 KB)
- [tool-contract](stable/internals/tool-contract.md): what a tool folder holds, the search path, every tool.toml section and key, render.py, providers, and what the runner does per point (12 KB)
- [views](stable/internals/views.md): the views of a run's event stream: one reducer and a renderer, the same in the run, in heimdall runs -w and over a journal (4 KB)

## stable/design/decisions

- [decisions-architecture](stable/design/decisions/architecture.md): why Heimdall is shaped as it is: processes, one flat runner, no libraries, where things live (5 KB)
- [decisions-chain](stable/design/decisions/chain.md): why tools connect and run as they do: FIFOs, stages, shards, context files, tool folders (3 KB)
- [decisions-cluster](stable/design/decisions/cluster.md): why Heimdall runs on a Slurm cluster and on other sites as it does: a machine's role, submissions and workers, the probe, sync to a client, twins, the image route (7 KB)
- [decisions-drawing](stable/design/decisions/drawing.md): why pages are drawn as they are: the backends there were, Paint and its retirement, one drawer and one style, the engine's port (10 KB)
- [decisions-errand-file](stable/design/decisions/errand-file.md): why an errand file is read as it is: forms, imports, vars, defaults, paths (9 KB)
- [decisions-identity](stable/design/decisions/identity.md): why identity, seeds and skipping work as they do (5 KB)
- [decisions-plots](stable/design/decisions/plots.md): why plots and figures work as they do: labels, sets, figures, plot documents, looks, the plot command (the drawer: decisions-drawing) (10 KB) ⟵ live: live-documents, live-stats-folders
- [decisions-quantities](stable/design/decisions/quantities.md): why sweeps, quantities and points work as they do (2 KB)
- [decisions-reports](stable/design/decisions/reports.md): why heimdall u-res report works as it does (3 KB)
- [decisions-run](stable/design/decisions/run.md): why a run plans and records as it does: records, logs, serials, stages, the command line (12 KB)
- [decisions-stack](stable/design/decisions/stack.md): why the stack is built as it is: recipes, toolkits, the conda base, Himinbjorg, images, the cluster (3 KB) ⟵ live: live-installer
- [decisions-stat-sets](stable/design/decisions/stat-sets.md): why statistics are measured once and drawn as views: the stamps, stat sets apart from plot sets, the ensemble, the ranking chain, analyses, forms and views (7 KB)
- [decisions-statistics](stable/design/decisions/statistics.md): why the statistics and the ranking work as they do: what is measured, the summary, the loss, gates, marginals, the method record (11 KB)
- [decisions-watching](stable/design/decisions/watching.md): why a run is shown and followed as it is: views, the event stream, the registry, workers, queues, pausing and stopping (9 KB)

## stable/design

- [glossary](stable/design/glossary.md): Heimdall's words beyond the model's core vocabulary; the core ones are in the model page (7 KB)
- [history](stable/design/history.md): where Heimdall came from, in a dozen lines (1 KB)
- [principles](stable/design/principles.md): the principles behind Heimdall's shape, each with what it buys and what it costs (4 KB)
- [refused](stable/design/refused.md): what Heimdall deliberately does not do, and why (1 KB)

## live

- [live-documents-tex](live/documents-tex.md): the documents engine's TeX (round 43): a document's TeX is a project of named files, typeset by latexmk alone; Heimdall's own TeX Live (5 KB)
- [live-documents-web](live/documents-web.md): the one shell's other pages (round 57): a set's gallery, the sets' index and a stat set's explorer, which weighs its categories and observables again live (5 KB)
- [live-documents](live/documents.md): the documents engine (round 43): a document is one tree built from TOML presets and walked by a TeX and an HTML renderer; the summary and the report (round 57) are its presets (12 KB)
- [live-duet-contour](live/duet-contour.md): a duet's pair drawn as a contour of its values' numbers, [duet] form, levels, best_lines (the developer's, 2026-12-13) (2 KB)
- [live-formats](live/formats.md): the files plot reads, by ending: YODA's as they are; tables, HEPData submissions, ROOT files converted first; heimdall utils hepdata; rt2yd (7 KB)
- [live-installer](live/installer.md): round 58: ./install.sh and recipes/install.py, one way in; the modes (native, an image built, an image taken), the questions, the saved answers, the progress drawn (9 KB)
- [live-issues-59](live/issues-59.md): round 59's fixes of the accumulated issues (2026-12-13): cores in a Slurm job, an errand's Run rows, and what each fix changes for a reader (10 KB)
- [live-rebuild-all](live/rebuild-all.md): --rebuild-all rebuilds every non-ready-made, non-external package in a given packages=... plan, or every installed one when packages= is omitted (1 KB)
- [live-recipes](live/recipes.md): round 58: one recipe system; what the recipes and the engine now hold (the installer: live-installer) (8 KB)
- [live-spare-shards](live/spare-shards.md): spare shards (V596): `spares = K` beside a plain split runs K more shards of the same size, the first N complete are merged and the rest stopped; built by round 54 (4 KB)
- [live-stats-folders](live/stats-folders.md): a Run's statistics/ as numbers/ and views/, flat until the errand declares a stat set of its own, then statistics/<set>/numbers and views (3 KB)
- [live-view-layout](live/view-layout.md): the stats views' sizes, text, markers and lines as look keys, [stats.layout] and a view's own [stats.view.<view>] in a house style.toml; round 52 (P1–P5 done) (12 KB)
