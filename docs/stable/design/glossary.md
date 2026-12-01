---
id: glossary
summary: Heimdall's words beyond the model's core vocabulary; the core ones are in the model page
---

# Glossary

The core words (assignment, errand, configuration, Run, job, quantity, point, tool, group, stage, object, figure, page) are in [model](../start/model.md).

| Term | Means |
|---|---|
| **Heimdall** | the framework's repository, `$HEIMDALL` |
| **Himinbjorg** | what a machine built, `$HEIMDALL_MACHINE`, by default `~/Himinbjorg` (once: machine root) |
| **work dir** | a folder whose `heimdall.toml` has `[work]`: a study |
| **package** | a recipe of the stack |
| **library** | what a `// requires:` line names, from `env/stack.toml` |
| **tool folder** | what the runner knows about a kind of tool |
| **toolkit** | a named set of packages (`@primary`, yours); an **isolated** one has its own `stacks/<toolkit>/` |
| **base** | the conda environment the stack builds with |
| **card** | a tool's native configuration file. A **base card** is yours; a **point card** is what the runner renders from it |
| **cell** | a group of points sharing a page |
| **set** | a named choice of cells and curves; `totality` when there are none |
| **integrated program** | one process running what a chain would, given the chain's cards |
| **sidecar** | a producer's small JSON beside its product: written, σ, seeds |
| **identity** | the hash of what decides a point's result |
| **plot document** | `results/<A>/<E>/<R>/plot.toml`, what every drawing reads |
| **AER** | a Run named as a target: `<A>/<E>/<R>` (assignment, errand, Run folder) |
| **appendixes** | `prefix` and `suffix`: the names whose tags make a Run's folder, `<prefix tags>_<folder>_<suffix tags>` (by default `NN_<folder>`) |
| **AE** | an errand named as a target: `<A>/<E>`, each of its Runs; `<A>/<E>/across`, the errand's own document and statistics |
| **record** | a Run's folder in `records/`; with its snapshot, itself a config |
| **JOB** | a job as a command names it: `N` (the current list's `[N]`), `pid:N` or `id:<tail>` |
| **queue**, **head**, **place**, **behind** | jobs that run one after another: the head runs, each other job has a place and waits **behind** the one before |
| **held**, **cancelled** | a queued job waiting until dispatched; one that left its queue unrun (`runs --cancel`) |
| **preset** | one of Heimdall's files of defaults, `heimdall:<name>`: `framework/presets/<name>.toml`, read under a config |
| **baseline** (of a Run) | what a configuration gives every point before a point's own values; two runs with one baseline are one Run |
| **reference** | the curve a page is compared against: the data, else a curve `[stats].reference` names |
| **statistics** | the stage, its folder `statistics/` and its tables (`statistics.csv`); `stats` is the short form in commands and keys (`[stats]`, `heimdall u-res stats`, the `stats` stage, the `measuring` section) |
| **metric** | one quantity the statistics stage computes (`chi2_ndf`, …), for one curve against its page's reference, in one **category** (what it asks) with a **polarity** (which way is better); a figure of them is a metric figure. **Measure** is the verb |
| **rank** | reading the metrics in order (`heimdall u-res rank`, `[ranking]`); never "score" |
| **number** | a numeric value; "How the numbers are made" says how every shown number is made |
| **tag** | a quantity value's short name, and only that: a point's name part, `quantity=tag` in a selector, a value's look `{ tag = … }`, a derived axis's or a merge entry's `tag` |
| **mark** | a Run's short name, kept with it, never hashed (once: its tag): `[errand].mark`, `run --mark`, `heimdall u-rec mark`, the across axis `@mark` |
| **label** | the text shown for a thing: a value's, a configuration's, a curve's, and a Run's labels (`key=value`, an across page's `@key`) |
| **name** | the identifier of a table entry: a configuration, a figure, a set, a tool table (`[tools.<name>]`) |
| **title** | the text above a page or a figure, and a configuration's `title` |
| **cost** | a metric's value on a page made comparable: 0 within its good threshold, 1 at bad, compressed beyond |
| **loss** | a page's: the RMS of its categories' costs; a point's: the mean of its page losses. Lower is better (once: score) |
| **gate** | an opt-in threshold that, failed on a page, **vetoes** its point: ranked after every point that passes |
| **broken** (point) | one whose integrity cost is past bad: ranked as any point, left out of the marginals |
| **Grand Ranking**, **leaderboard** | the whole ordering of a set's points by loss; its table |
| **slice** | the points sharing one value of a quantity |
| **stratum**, **peer group** | the points equal to one on every other varied quantity |
| **marginal**, **matched effect** | a quantity's table, a row a value; a value's trimmed mean log loss against its strata |
| **head to head** | a page played as matches between each pair of its curves |
| **method record** | the choices a ranking applied, each with its source, shown as "Made by" |
| **live doc**, **crystallise** | see [work](../../rules/work.md) |
