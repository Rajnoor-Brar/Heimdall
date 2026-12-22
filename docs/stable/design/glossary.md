---
id: glossary
summary: Heimdall's words beyond the model's core vocabulary; the core ones are in the model page
---

# Glossary

The core words (assignment, errand, configuration, Run, job, quantity, point, tool, group, stage, object, figure, page) are in [model](../start/model.md).

| Term | Means |
|---|---|
| **Heimdall** | the framework's repository, `$HEIMDALL` |
| **Himinbjorg** | what a machine built, `$HIMINBJORG`, by default `~/Himinbjorg` (once: machine root, `$HEIMDALL_MACHINE`) |
| **site**, **twin** | another machine this work dir runs on; the work dir there holding its configs, modules and tools |
| **shard**, **merged point** | one part of a point split by `[errand]`'s `combine` or `shards`, run as a point; the point its shards merge into |
| **copies** | K processes of one tool table in a point, each on a share of the events, merged into its output (once: shards) |
| **work dir** | a folder whose `heimdall.toml` has `[work]`: a study |
| **package** | a recipe of the stack |
| **library** | what a `// requires:` line names, from `env/stack.toml` |
| **tool folder** | what the runner knows about a kind of tool |
| **toolkit** | a named set of packages (`@primary`, yours); an **isolated** one has its own `stacks/<toolkit>/` |
| **base** | the conda environment the stack builds with |
| **card** | a tool's native configuration file. A **base card** is yours; a **point card** is what the runner renders from it |
| **batch** | the points sharing a page of a plot set, its folder there and `{batch}` (once: cell) |
| **cell** | one place of a grid: a table's, a heat map's, a layout's |
| **plot set**, **stat set** | a named choice of batches and curves, drawn (`totality` when none is named); a named choice of points and observables, measured and ranked (`all` always there) |
| **integrated program** | one process running what a chain would, given the chain's cards |
| **sidecar** | a producer's small JSON beside its product: written, σ, seeds |
| **identity** | the hash of what decides a point's result |
| **plot document** | `results/<A>/<E>/<R>/plot.toml`, what every drawing reads |
| **AER** | a Run named as a target: `<A>/<E>/<R>` (assignment, errand, Run folder) |
| **appendixes** | `prefix` and `suffix`: the names whose tags make a Run's folder, `<prefix tags>_<folder>_<suffix tags>` (by default `NN_<folder>`) |
| **AE** | an errand named as a target: `<A>/<E>`, each of its Runs; `<A>/<E>/across`, the errand's own document and statistics |
| **record** | a Run's folder in `records/`; with its snapshot, itself a config |
| **launch** | one `heimdall run` of a Run: it has an attempt number, and its own logs |
| **overseer**, **foreman**, **worker** | a launch's staff: who hands out the work; who holds workers (on Slurm, a job); who runs one task at a time |
| **task**, **try** | a point, shard, merge or stage as the overseer hands it out; one go at it |
| **unit** | what one worker runs: a point, or a shard of one |
| **ask** | what a person wants of a live Run: stop, kill, pause, resume, cancel, foremen |
| **beat** | the few numbers each member of the staff sends up as it works |
| **preset** | one of Heimdall's files of defaults, `heimdall:<name>`: `framework/schemas/presets/<name>.toml`, read under a config |
| **baseline** (of a Run) | what a configuration gives every point before a point's own values; two runs with one baseline are one Run |
| **observable** | an object of the Run by its YODA path, or a region of one: what a stat set measures |
| **lens** | how a curve is shaped before it is measured: normalisation, window, voids, reference |
| **reference** | the curve a curve is compared against: the data, else a point the lens names, else the set's **ensemble** (the median of its other points, a diagnostic) |
| **statistics** | the stage, its folder `statistics/` and its tables (`statistics.csv`); `stats` is the short form in commands and keys (`[stats]`, `heimdall u-res stats`, the `stats` stage, the `measuring` section) |
| **metric** | one quantity the statistics stage computes (`chi2_ndf`, …), for one curve against its reference on one observable, in one **category** (what it asks) with a **polarity** (which way is better). **Measure** is the verb |
| **rank** | reading the metrics in order (`heimdall u-res rank`, `[ranking]`); never "score" |
| **number** | a numeric value; "How the numbers are made" says how every shown number is made |
| **tag** | a quantity value's short name, and only that: a point's name part, `quantity=tag` in a selector, a value's look `{ tag = … }`, a derived axis's or a merge entry's `tag` |
| **mark** | a Run's short name, kept with it, never hashed (once: its tag): `[errand].mark`, `run --mark`, `heimdall u-rec mark`, the across axis `@mark` |
| **label** | the text shown for a thing: a value's, a configuration's, a curve's, and a Run's labels (`key=value`, an across page's `@key`) |
| **name** | the identifier of a table entry: a configuration, a figure, a set, a tool table (`[tools.<name>]`) |
| **title** | the text above a page or a figure, and a configuration's `title` |
| **cost** | a metric's value on an observable made comparable: 0 within its good threshold, 1 at bad, compressed beyond |
| **loss** | an observable's: the mean of its categories' costs; a point's: the mean over its observables (`over_objects`). Lower is better (once: score) |
| **gate** | an opt-in threshold that, failed on an observable, **vetoes** its point: ranked after every point that passes |
| **broken** (point) | one whose integrity cost is past bad: ranked as any point, left out of the marginals |
| **Grand Ranking**, **leaderboard** | the whole ordering of a set's points by loss; its table |
| **slice** | the points sharing one value of a quantity |
| **stratum** (of a stat set) | a point's tags of the set's `within` quantities: ranked apart, a leaderboard each; the tables' `stratum` column |
| **peer group** | the points equal to one on every other varied quantity, a marginal's unit; `stratum_weights`, the record's "strata of q" and a duet's cell call it a stratum too, kept by decision (2026-12-13): a stratum *of a stat set* is `within`'s, any other a peer group |
| **marginal**, **matched effect** | a quantity's table, a row a value; a value's trimmed mean log loss against its strata |
| **head to head** | an observable played as matches between each pair of its points |
| **method record** | the choices a ranking applied, each with its source, shown as "Made by" |
| **document** | a tree of parts, sections and blocks built from a preset, rendered to a web page and a TeX project ([documents](../internals/documents.md)): a summary, a report |
| **part**, **section**, **block** | a document's top level (an appendix is one, lettered); a part's unit, with an anchor; a section's unit, of one kind (`view`, `table`, `prose`, …) |
| **document preset**, **recipe** | `documents/presets/<name>.toml`, a document's parts and sections; what lays over one: `[stats.summary]`, a report's `[report]` |
| **finding** | a template's sentence of a set's own numbers, each linked to its method line |
| **gallery** | a set's pages in the shell, `plots/<set>/index.html` |
| **explorer**, **recorded** | a stat set's page that weighs its categories and observables again, `explorer.html`; it shown as measured, saying why |
| **live doc**, **crystallise** | see [work](../../rules/work.md) |
| **panel**, **chart** | an axes and what is drawn on it; a panel drawn by one form from one table |
| **form** | a way of drawing a table: it draws and computes nothing |
| **view** | a question a stat set's tables answer, a composition of forms: an entry of the [catalogue](../../reference/views.md) |
| **composition**, **encoding** | how a view places its forms (`layer`, `sides`, `facets`, `repeat`, `concat`, `split`); which column a form reads as x, y, colour, text or group |
