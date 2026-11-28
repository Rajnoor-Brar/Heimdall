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
| **AER** | a Run named as a target: `<A>/<E>/<R>` (assignment, errand, Run folder `NN_<label>`) |
| **AE** | an errand named as a target: `<A>/<E>`, each of its Runs; `<A>/<E>/across`, the errand's own document and statistics |
| **record** | a Run's folder in `records/`; with its snapshot, itself a config |
| **preset** | one of Heimdall's files of defaults, `heimdall:<name>`: `framework/presets/<name>.toml`, read under a config |
| **baseline** (of a Run) | what a configuration gives every point before a point's own values; two runs with one baseline are one Run |
| **reference** | the curve a page is compared against: the data, else a curve `[stats].reference` names |
| **metric** | a number for one curve against its page's reference, in one **category** (what it asks) with a **polarity** (which way is better) |
| **cost** | a metric's value on a page made comparable: 0 within its good threshold, 1 at bad, compressed beyond |
| **loss** | a page's: the RMS of its categories' costs; a point's: the mean of its page losses. Lower is better (once: score) |
| **gate** | an opt-in threshold that, failed on a page, **vetoes** its point: ranked after every point that passes |
| **Grand Ranking**, **leaderboard** | the whole ordering of a set's points by loss; its table |
| **slice** | the points sharing one value of a quantity |
| **stratum**, **peer group** | the points equal to one on every other varied quantity |
| **marginal**, **matched effect** | a quantity's table, a row a value; a value's trimmed mean log loss against its strata |
| **head to head** | a page played as matches between each pair of its curves |
| **method record** | the choices a ranking applied, each with its source, shown as "Made by" |
| **live doc**, **crystallise** | see [work](../../rules/work.md) |
