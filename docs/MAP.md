# Map

Generated: `heimdall build --framework docs`. One line a page: what it holds, its size.
`⟵ live:` a live doc changes that page, and wins until crystallised (see `work`).

## rules

- [code](rules/code.md): how code here is written; rules that hold across modules and are not visible from one file (2 KB)
- [invariants](rules/invariants.md): what must never happen in this repo and on this machine, and why; read before acting (3 KB)
- [work](rules/work.md): where work in progress lives; the pipeline from audit or spec to a closed round; the live-doc format; the crystallise protocol (8 KB)
- [writing](rules/writing.md): how a page is written, where a fact belongs, how anything cites anything (3 KB)

## client

- [context](client/CONTEXT.md): what an AI working in a work dir needs first; heimdall context prints it (12 KB)

## reference

- [commands](reference/commands.md): every heimdall command and its arguments (24 KB)
- [keys](reference/keys.md): every setting in one line each, for grep: key, type, default (12 KB)

## reference/settings

- [settings-cluster](reference/settings/cluster.md): every key of [cluster], for running a job on Slurm (4 KB)
- [settings-errand](reference/settings/errand.md): every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect (24 KB)
- [settings-plot](reference/settings/plot.md): every key of [plot] and its tables, its figures and runs together, and [stats] and [ranking]: type, default, values, effect (36 KB)
- [settings-report](reference/settings/report.md): every key of a report's recipe: [report] and [[report.section]] (10 KB)
- [settings-stack](reference/settings/stack.md): every setting of the stack's build: what is built, with what, how many cores, nested as the file nests them (6 KB)
- [settings-style](reference/settings/style.md): every look key of [plot]'s tables (a figure's, a set's, a style file's), nested as the tree nests them (11 KB)
- [settings-tools](reference/settings/tools.md): every key of a [tools.<name>] table, and each standard tool's own options (5 KB)

## stable/start

- [everyday](stable/start/everyday.md): the everyday commands and what to write for the common needs, on one page (2 KB) ⟵ live: live-cli-shape, live-stages, live-vocabulary
- [first-run](stable/start/first-run.md): a first run from a new work dir to drawn pages, what to look at, and how a job behaves on a terminal (3 KB) ⟵ live: live-job-queue
- [model](stable/start/model.md): what Heimdall is, how a run works, the core vocabulary, and the three places files live (4 KB) ⟵ live: live-stages, live-vocabulary

## stable/guide

- [chains](stable/guide/chains.md): chains of tools: file chains, other generators, comparing generators and setups, stages made once (5 KB)
- [errand-file](stable/guide/errand-file.md): an errand file's anatomy, a complete example, which value wins, imports and starting a new assignment (8 KB) ⟵ live: live-job-queue, live-mpl-backend, live-plot-tree, live-schema-walk, live-scorched-earth, live-v3-model, live-vocabulary
- [guide-failures](stable/guide/failures.md): what to do when a point fails, and what each common refusal means (4 KB)
- [housekeeping](stable/guide/housekeeping.md): check, status, clean, reproduce, diff, and pinning which stack a study was made with (3 KB)
- [outputs](stable/guide/outputs.md): what a run writes and where: records, results, reports, cache; what is kept; what may be deleted (7 KB) ⟵ live: live-library-twins, live-live-view, live-plot-tree
- [overlay](stable/guide/overlay.md): heimdall overlay: any YODA or ROOT files on one page, with no errand file (1 KB)
- [paths](stable/guide/paths.md): how a path in an errand file resolves, how a Run's folder is named, and every placeholder (7 KB)
- [plots-across](stable/guide/plots-across.md): the Runs of an errand on one page: [plot.across], @events, @mark, [from], prefer and ignore (4 KB) ⟵ live: live-vocabulary
- [plots-curves](stable/guide/plots-curves.md): curves' labels and looks, per quantity value, per tag across Runs, and bands (3 KB) ⟵ live: live-mpl-backend, live-plot-style-keys
- [plots-data](stable/guide/plots-data.md): reference data on pages, why the map is explicit, and ratio pads (1 KB)
- [plots-figures](stable/guide/plots-figures.md): figure classes and what each builds, types, and how a figure inherits [plot] (5 KB) ⟵ live: live-plot-style-keys, live-schema-walk
- [plots-sets](stable/guide/plots-sets.md): pages of chosen points: the totality set, named sets with page axes and curve groups, where, a list of pages, derived axes, looks, short forms, split (10 KB) ⟵ live: live-pages-list-order, live-plot-style-keys, live-vocabulary
- [plots-statistics](stable/guide/plots-statistics.md): the numbers behind each page: when a set is measured, [stats], statistics.csv's columns and sidecar, the metrics, the bar graphs (7 KB) ⟵ live: live-stages, live-vocabulary
- [plots-style](stable/guide/plots-style.md): how a page's look is layered, a style file, legends outside the frame, and seeing the merged style (4 KB) ⟵ live: live-mpl-backend, live-plot-style-keys, live-plot-tree
- [plots-summary](stable/guide/plots-summary.md): a set's summary: summary.pdf typeset by pdflatex, summary.html, its sections and leaderboard, density, its words, and what happens without TeX (6 KB)
- [plots](stable/guide/plots.md): how a run's pages get made, and how to get the ones you want; objects, figures, pages and sets (9 KB) ⟵ live: live-mpl-backend, live-plot-tree, live-stages
- [programs](stable/guide/programs.md): your own programs in a chain: a module, an integrated program, an exec tool, a tool folder of your own (4 KB)
- [ranking](stable/guide/ranking.md): the Grand Ranking: how statistics.csv becomes each point's loss and rank; costs, gates, the leaderboard, marginals, baseline, the method record, heimdall rank (10 KB) ⟵ live: live-ranking-broken, live-thresholds-order, live-vocabulary
- [reports](stable/guide/reports.md): heimdall report: an A4 report of Runs' pages and numbers; recipes, sections, what it draws for itself, where it is built (8 KB) ⟵ live: live-stages
- [results-python](stable/guide/results-python.md): reading a run's results from Python, for notebooks and statistics tools (1 KB)
- [scale](stable/guide/scale.md): making a study bigger: more Rivets, several points at once, replicas and combine, seeds, several event counts, Slurm (6 KB)
- [sweeps](stable/guide/sweeps.md): recipes for varying things: grids, zips, fixed values, native keys, analysis options, several configurations, listed points (4 KB)
- [validation](stable/guide/validation.md): every rule checked at plan time, C1–C14, with an example message (4 KB) ⟵ live: live-schema-walk, live-scorched-earth
- [watching](stable/guide/watching.md): looking before running, subsets, reruns, following a job, and a Run's record as a config (5 KB) ⟵ live: live-job-queue, live-live-view, live-vocabulary

## stable/tools

- [tools-delphes](stable/tools/delphes.md): the delphes tool: it reads a file, never a FIFO; its card and count check (1 KB)
- [tools-exec](stable/tools/exec.md): the exec tool: any executable; heimdallkit; turning a program into a tool folder of your own (1 KB)
- [tools-herwig](stable/tools/herwig.md): the herwig tool: read and run, beams in Herwig's slots, its four PDF objects, the repository (2 KB)
- [tools-madgraph](stable/tools/madgraph.md): the madgraph tool: proc card, launch script, the cached process directory, showering its LHE (1 KB)
- [tools-merge](stable/tools/merge.md): the merge tool: rivet-merge, in post; also what shards, combine and merged figures use (1 KB)
- [tools-module](stable/tools/module.md): the module tool: running a Module.hh program; its config, counts and integrated programs (1 KB)
- [tools-overview](stable/tools/overview.md): the standard tools at a glance; tools, packages and libraries; what is not a tool (4 KB) ⟵ live: live-cli-shape
- [tools-plotmerge](stable/tools/plotmerge.md): the plotmerge tool: the sweep in one file, as a copy elsewhere or a YODA version (0 KB)
- [tools-pythia](stable/tools/pythia.md): the pythia tool and App_Pythia: its card, what the runner owns, dealing events, the sidecar, what running it taught us (5 KB)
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
- [images](stable/setup/images.md): Heimdall and Himinbjorg as one Apptainer image: building, using, what it can and cannot do (2 KB) ⟵ live: live-ci-retired
- [platforms](stable/setup/platforms.md): what differs on Ubuntu and on macOS; what is proven and what is not (2 KB)
- [stack](stable/setup/stack.md): how build_stack.py builds the stack: settings and their layers, cores, resuming, downloads, adding a package, what each package is (7 KB)
- [toolkits](stable/setup/toolkits.md): which set of packages to build: every toolkit, writing your own, isolated stacks, ready-made from conda-forge (4 KB)
- [verify](stable/setup/verify.md): how to check a new or changed machine: doctor, the support matrix, the tests, and comparing physics against a kept point (2 KB) ⟵ live: live-ci-retired

## stable/internals

- [build](stable/internals/build.md): make, heimdall build, the rules, // requires:, the flag cache, and what rebuilds what (4 KB)
- [caches](stable/internals/caches.md): the prepare cache: what it keeps, its key, what counts as a hit (2 KB)
- [connections](stable/internals/connections.md): how tools connect: FIFOs, files, products, the rules checked at plan time, the context file, sharding (3 KB)
- [cxx-kits](stable/internals/cxx-kits.md): writing C++ here: Module.hh, integrated programs, Status.hh and the status protocol, heimdallkit (6 KB)
- [data-model](stable/internals/data-model.md): the runner's types, which module owns each, and what each holds (4 KB) ⟵ live: live-v3-model
- [docs-system](stable/internals/docs-system.md): how the docs are generated and checked; the page model, the map, the drift report, the site (2 KB)
- [events](stable/internals/events.md): how a tool's status reaches the views: pipes, filter rules, digests, the event stream and its listeners, the views (7 KB) ⟵ live: live-live-view
- [extending](stable/internals/extending.md): how to add a standard tool, a plot backend or a figure class, and what each must touch (4 KB) ⟵ live: live-schema-walk
- [failures](stable/internals/failures.md): how a chain of processes fails and how each way is handled; attribution; exit codes (2 KB) ⟵ live: live-scorched-earth
- [identity](stable/internals/identity.md): what a point's identity hashes, how seeds follow from it, what skips a point and what reruns it; the library key; a Run's baseline, which is no identity (8 KB) ⟵ live: live-code-health, live-v3-model
- [layout](stable/internals/layout.md): Heimdall's folders, Himinbjorg's and a work dir's; what is in git; how the roots are found; where a run's files go (5 KB)
- [live-runs](stable/internals/live-runs.md): a run as a worker and a client; a plot job; signals and pausing; the run registry, an entry, its state and its stage as values (8 KB) ⟵ live: live-job-queue, live-live-view
- [paint](stable/internals/paint.md): Paint inside: the order of a page's arithmetic, drawing, heat maps, dumps; what is load-bearing (4 KB)
- [plot-backends](stable/internals/plot-backends.md): how the backends beside Paint draw the same pages, what they honour and refuse (2 KB) ⟵ live: live-mpl-backend
- [plot-stage](stable/internals/plot-stage.md): the plot stage inside: members, the merged sweep, page documents, drawing, its lock and steps, when statistics are measured or kept, what a record gives a drawing (9 KB) ⟵ live: live-stages
- [provenance](stable/internals/provenance.md): what a run records and where: provenance.json, attempts.jsonl, points.json, mark, identity.json (4 KB) ⟵ live: live-vocabulary
- [run-flow](stable/internals/run-flow.md): a run from command to pages: configuration then execution, planning, which Run, one point, scopes, points at once, several runs, combine, and where each check lives (11 KB) ⟵ live: live-job-queue, live-stages
- [run-queue](stable/internals/run-queue.md): a run queued to another waits for it; a sweep of runs is such a queue; dispatch, forget and a queue lost to a reboot (7 KB) ⟵ live: live-job-queue
- [runner](stable/internals/runner.md): the runner's modules and ranks, what each owns, what plugins may import; the C++ files and what each links (12 KB) ⟵ live: live-code-health
- [runs-listing](stable/internals/runs-listing.md): heimdall runs: the current list and the history lists, a run's block, its colours and its end; a run's name by its form; resuming, running again, changing its points while it runs (8 KB) ⟵ live: live-job-queue
- [testing](stable/internals/testing.md): the test suites, how they isolate themselves, the gates, and what holds the docs (4 KB) ⟵ live: live-test-report-marker
- [tool-contract](stable/internals/tool-contract.md): what a tool folder holds, the search path, every tool.toml section and key, render.py, providers, and what the runner does per point (11 KB)

## stable/design/decisions

- [decisions-architecture](stable/design/decisions/architecture.md): why Heimdall is shaped as it is: processes, one flat runner, no libraries, where things live (4 KB)
- [decisions-chain](stable/design/decisions/chain.md): why tools connect and run as they do: FIFOs, stages, shards, context files, tool folders (2 KB)
- [decisions-errand-file](stable/design/decisions/errand-file.md): why an errand file is read as it is: forms, imports, vars, defaults, paths (5 KB)
- [decisions-identity](stable/design/decisions/identity.md): why identity, seeds and skipping work as they do (4 KB)
- [decisions-plots](stable/design/decisions/plots.md): why plots and figures work as they do: backends, labels, sets, plot documents, looks, the plot command (statistics and ranking: decisions-statistics) (8 KB)
- [decisions-quantities](stable/design/decisions/quantities.md): why sweeps, quantities and points work as they do (2 KB)
- [decisions-reports](stable/design/decisions/reports.md): why heimdall report works as it does (3 KB)
- [decisions-run](stable/design/decisions/run.md): why a run behaves and records as it does: views, records, logging, pausing, the registry (12 KB)
- [decisions-stack](stable/design/decisions/stack.md): why the stack is built as it is: recipes, toolkits, the conda base, Himinbjorg, images, the cluster (3 KB)
- [decisions-statistics](stable/design/decisions/statistics.md): why the statistics and the ranking work as they do: what is measured, the summary, the loss, gates, marginals, the method record (10 KB)

## stable/design

- [glossary](stable/design/glossary.md): Heimdall's words beyond the model's core vocabulary; the core ones are in the model page (3 KB) ⟵ live: live-cli-shape, live-job-queue, live-scorched-earth, live-stages, live-v3-model, live-vocabulary
- [history](stable/design/history.md): where Heimdall came from, in a dozen lines (1 KB)
- [principles](stable/design/principles.md): the principles behind Heimdall's shape, each with what it buys and what it costs (4 KB)
- [refused](stable/design/refused.md): what Heimdall deliberately does not do, and why (1 KB)

## live

- [live-ci-retired](live/ci-retired.md): The hand-started CI workflow and its Dockerfile are retired; heimdall image's Apptainer recipe stays. (1 KB)
- [live-cli-shape](live/cli-shape.md): The command line has one spelling for each thing it does: -D overrides, --sets picks sets, --plan looks, --yes confirms. (8 KB)
- [live-code-health](live/code-health.md): Each runner file holds one job: the large ones are cut into families of modules, identity sits apart, and the style files and the parser are read once. (4 KB)
- [live-job-queue](live/job-queue.md): The job queue's rules in runner/jobqueue.py, --queued-to puts a job last, --priority, --prioritise, runs --cancel; one JOB form, runs -w/-s. (9 KB)
- [live-library-twins](live/library-twins.md): Two points of one run that share a library entry run it once; the others wait for it and come from the library. (1 KB)
- [live-live-view](live/live-view.md): The live view fits its terminal; late watchers get a snapshot and grids; one run.jsonl a run, compacted when clean; Ctrl-C leaves, s stops. (11 KB)
- [live-mpl-backend](live/mpl-backend.md): The mpl backend drawn from the page document and base.toml; mkhtml's look the default in both backends; one key one meaning; palettes. (10 KB)
- [live-pages-list-order](live/pages-list-order.md): On a list of pages with curves left out, a page's curves sort by the values of the axes that label them. (2 KB)
- [live-plot-style-keys](live/plot-style-keys.md): Round 08's style keys in both backends: colours with alpha, markers by name, heat.map, the alphas, output.background and aspect, each axis's ticks, grid, scale, palettes. (10 KB)
- [live-plot-tree](live/plot-tree.md): Round 09: [plot] is one tree by object, the look's keys in its tables at base.toml's paths; [plot.style] is gone; one spelling rule for keys. (5 KB)
- [live-ranking-broken](live/ranking-broken.md): A point whose integrity cost is past bad is broken, and leaves the marginals with gates on or off; its count stands beside the vetoed. (2 KB)
- [live-schema-walk](live/schema-walk.md): One walk of the schema checks every table of an errand file and a plot document because it is there; figure classes are data. (5 KB)
- [live-scorched-earth](live/scorched-earth.md): One errand-file form: a file that is not v3 is refused, and an old key or table is an unknown one, with no rename named. (7 KB)
- [live-stages](live/stages.md): A job is seven stages walked in order, each a unit with one outcome; the plot stage draws, and the stats stage measures. (10 KB)
- [live-test-report-marker](live/test-report-marker.md): test_plot_stage.py leaves a set's report out unless a test is marked report: the file runs in about 2½ minutes, not 9. (1 KB)
- [live-thresholds-order](live/thresholds-order.md): A [ranking].thresholds pair whose good is past its bad for the metric's polarity is refused when the file is read. (1 KB)
- [live-v3-model](live/v3-model.md): The model speaks the errand file's words: config.parse reads the file as written, and nothing translates it to v2. (6 KB)
- [live-vocabulary](live/vocabulary.md): Round 10: one word, one meaning; a Run's tag is its mark, a tool table's tag its name; the glossary rows for the crystallise. (4 KB)
