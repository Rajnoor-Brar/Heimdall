---
id: settings-errand
summary: every key of an errand file's [file], [errand], [cfgs.*] and [quantities.*]: type, default, values, effect
code: framework/schemas/run.toml
generated: true
---

Generated from the code; change it there. `heimdall explain <key>` says the same. Plot, tool and cluster keys have their own pages.

# `[file]`

[`master`](#master) · [`import`](#import) · [`presets`](#presets) · [`drop`](#drop) · [`vars`](#vars) · [`meta`](#meta)

## `master`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

Overlays the tool folders' mappings key by key (`[quantities.<tool>.compatible_quantities]`): an entry for a (tool, quantity) pair replaces the framework's. The file must exist.

## `import`

| Type | Default | Acceptable |
|---|---|---|
| string or list of strings or tables | — | — |

Errand files this one starts from, in order, named as `heimdall run` names a config: `name` is beside this file (`configs/<folder>/name.toml`), `<folder>/<E>` another folder's, `./…` from the work dir; `.toml` optional. **This file wins**: a quantity or configuration of the file replaces the imported one whole; a tool table, `[plot]`, `[slurm]` and `[errand]`'s own keys merge key by key, tables recursively. Imports nest, depth-first; a circle is refused. Another folder's file keeps its bare paths beside itself. The file that imports sets its own `[errand].name` and `assignment`. An entry may be `{ from = "<config>", only = ["quantities", "cfgs.default", …] }`: only those tables or dotted keys, each of which the file must have.

## `presets`

| Type | Default | Acceptable |
|---|---|---|
| true or false or list of strings | — | — |

Heimdall's presets laid under this file and its imports, before them: left out (or `true`), `["heimdall:default"]`, Heimdall's default choices; `false`, none; a list, those in order, named as an import is. A preset holds `[stats]`, `[ranking]`, `[report]` and `[plot]` alone, and this file's keys win key by key; `drop` takes out what it gave. An imported file's presets are not read.

## `drop`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

Dotted keys (`cfgs.default4`, `plot.figures.statistics`, `quantities.radius`, `tools.jets`) taken out of what the imports brought in, before this file's own tables are laid over them. Each must name something an import gave, so a misspelt drop is refused rather than keeping what it meant to remove; a file that imports nothing has nothing to drop.

## `vars`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

`name = value`, cited in any string of the file as `{var:name}` and replaced when the file is read, after its imports and `-D`, so an identity sees only the result. A string that is exactly one var takes its value as it is: `events = "{var:events}"` is an integer, and a list stays a list; inside a longer string a var must be a scalar (`"rivet:{var:ana}"`). An unknown name is refused with the nearest. An imported file's `{var:…}` takes this file's value; its own `[file.vars]` come with whatever is taken of it, under this file's. `-D file.vars.<name>=…` changes one for a job.

## `meta`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Descriptive: it never changes a point. Any key is free text for people (`author`, `references`, …) except `versions = { pythia8 = "8.317", rivet = "4.1.3" }`: the packages of `env/stack.toml` the file was run with, each version a string. A version the stack does not have (`6.5` matches 6.5.6) is a **warning** in `--plan`, at the job's start and in `heimdall check`, which still passes: the job goes ahead, at your own risk. A package stack.toml does not name is refused, since its warning could never come.

# `[errand]`

[`name`](#name) · [`assignment`](#assignment) · [`configuration`](#configuration) · [`serial`](#serial) · [`prefix`](#prefix) · [`suffix`](#suffix) · [`events`](#events) · [`threads`](#threads) · [`library`](#library) · [`stages`](#stages) · [`draw`](#draw) · [`plot_from`](#plot_from) · [`description`](#description) · [`mark`](#mark) · [`sweep_runs`](#sweep_runs) · [`notify`](#notify) · [`chain`](#chain) · [`points`](#points) · [`plot_points`](#plot_points) · [`combine`](#combine) · [`shards`](#shards) · [`shard_events`](#shard_events) · [`spares`](#spares) · [`stage_weights`](#stage_weights) · [`task_weights`](#task_weights) · [`chain_weights`](#chain_weights) · [`before`](#before) · [`after`](#after) · [`generate_cards`](#generate_cards) · [`seed`](#seed) · [`commands`](#commands)

## `name`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The errand's folder name, `<E>` in `results/<A>/<E>/` (its Runs below it). It may be left out when every configuration names its own (`[cfgs.<name>].name`); a configuration with neither is refused. What is made for the errand as a whole (`plot <A>/<E>/across`, a compare figure) then needs the one name every configuration shares, or `[errand].name`.

## `assignment`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

It names where the errand's Runs, results and builds go, not where the file is: a file in `configs/x/` may name `assignment = "y"`, and its bare `card`, `import`, `master`, `filters` and `style_file` names are still beside it in `configs/x/`. A file outside `configs/<folder>/` names its own. Two files of one assignment in two folders may not write one Run folder.

## `configuration`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The configuration `heimdall run <file>` runs, a `[cfgs.<name>]` (C2). Under `sweep_runs` it may be left out.

## `serial`

| Type | Default | Acceptable |
|---|---|---|
| integer or table | — | — |

The prefix `NN_` of each Run's folder, `<E>/NN_<folder>`: **location, never identity**. Left out, the runner numbers it: the newest folder made from these inputs, else a new one. Set, a changed configuration is refused there rather than overwrite what it made (`--rerun` overwrites) A configuration inherits it from `[errand]`.

## `prefix`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The **appendixes**, `prefix` and `suffix`, name a Run's folder `<prefix tags>_<folder>_<suffix tags>`: each a list of quantities, a fixed one's tag appended, and two honorary ones, `serial` (the Run's `NN`) and `events` (its count, `10k`). Unset: `prefix = ["serial"]`, and `suffix = ["events"]` for a configuration whose `events` is a list, today's `NN_<folder>_<count>`. A name in both is the suffix's; one the configuration varies is left out, and --plan says so; a quantity with no tag here is refused. With no `serial` in either, the configuration has one Run. Location, never identity. A configuration inherits it from `[errand]`.

## `suffix`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The event count in a Run's folder name, in three forms (design 22, gate item 12): unset, `["events"]` when the configuration's `events` is a list (a folder a count), else none; `suffix = ["events"]`, always; `suffix = []`, never. The count is the configuration's: a merged point's shards share it under `append`, and each component has it under `stack` A configuration inherits it from `[errand]`.

## `events`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 1 |

Every configuration's event count, unless it gives its own. A configuration inherits it from `[errand]`.

## `threads`

| Type | Default | Acceptable |
|---|---|---|
| integer | `1` | at least 0 |

Default for configurations. `0` means every core, **resolved to a number at plan time**. A configuration inherits it from `[errand]`.

## `library`

| Type | Default | Acceptable |
|---|---|---|
| true or false or string | `true` | `true`, `false`, `"fill_only"`, `"existing_only"` |

The points library (records/<A>/library/), on by default: `true`: a generation point whose key (its identity without the card comments, so the point's name does not count) is already complete there is linked into this Run and skipped, and a missing one runs into the library and is linked; `"fill_only"`: the same, and the Run keeps no points folders, manifest or plot stage; `"existing_only"`: a Run of the points the library already holds, linked, and nothing generated: a point it lacks is planned, recorded `absent` ("not in the library") and never run, and plots skip it as a failed point; `false`: every point in the Run's own folders. A point whose folder in an existing Run holds anything stays the Run's own, run and skipped there, until `heimdall library adopt` pools it. `--rerun` reruns a library point in its entry, for every Run that links it. Never part of an identity or a seed. A configuration inherits it from `[errand]`.

## `stages`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | `["pre", "points", "combine", "post", "plots", "stats"]` | — |

The stages `heimdall run` walks, always in this order: `pre` (the prelim tools), `points` (each point's tool chain, into points/), `combine` (each combined group's merged files), `post` (the post tools), `plots` (the Run's pages, into plots/; its plot.toml is written whatever this says; `plot` is read as the same), `stats` (each set's numbers, views and summary, into statistics/), `report` (the Run's report.pdf, from its recipe). Left out: all but `report`. A configuration may set its own; `heimdall run --stages` replaces it for one job. `heimdall draw` and `report` do not read it: they run the stages they are given. Plots and stats off: `stages = ["pre", "points", "combine", "post"]` (the plot document is still written; `heimdall draw` draws it later); stats alone off: leave `stats` out. A configuration inherits it from `[errand]`.

## `draw`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The sets the plot stage draws, written as the Run's document's `[plot].draw` (`["totality", "pdf_by_generator"]`), so that sets defined once for the file are each drawn by the configurations they fit. Left out: `totality` only (logged when other sets exist). A configuration may set its own; `heimdall draw --sets` narrows one drawing. A configuration inherits it from `[errand]`.

## `plot_from`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The outputs a point's pages and statistics are read from, each a YODA product of the chain (`.yoda` or `.yoda.gz`) named as its `output` (`["jets.yoda"]`). Left out: every YODA product, in the chain's order, assembled into one file per point (round 49); an object in two of them is refused, naming both. A name no point writes is refused at plan time. A plot setting: never part of an identity. A configuration inherits it from `[errand]`.

## `description`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

What the errand is for.

## `mark`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

Default for configurations: a short name kept with the Run (its record's `mark` file and its plot document's `[source].mark`), which `heimdall runs`, `heimdall show` and a report show beside it. Never part of a point's identity: marking reruns nothing. `heimdall run … --mark NAME` gives one for a job; a Run that has a mark keeps it (`heimdall mark` changes it); `""` is none. A configuration inherits it from `[errand]`.

## `sweep_runs`

| Type | Default | Acceptable |
|---|---|---|
| true or false or list of strings | `false` | — |

`true`: `heimdall run <config>` runs every configuration, one after another, in the order of the file; `["a", "b"]`: these, in this order.

## `notify`

| Type | Default | Acceptable |
|---|---|---|
| string | `"none"` | `"none"`, `"desktop"` |

`"desktop"`: a desktop notification (`notify-send`) when `heimdall run` ends, with its verdict; never fails a job.

## `chain`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

Every configuration's tools, unless it gives its own. A configuration inherits it from `[errand]`.

## `points`

| Type | Default | Acceptable |
|---|---|---|
| string or list or table | — | — |

The configuration's points, one expression: a quantity's name is all its values (`points = "pdf"`); a table is a product, every combination, the first key slowest (`{ pdf = "all", sqrts = ["low", "high"] }`); a list is a sum, its terms in turn (`[{ pdf = "lo" }, { pdf = "ct18", ptref = "all" }]`). A product's values are a value spec: `all`, a bundle, a tag, a glob, `"!tag"`, a value, `"#N"`, or a list of those. A quantity a term leaves out takes its fixed value, and with none the card's own; a point is named by every quantity the expression names, in first-appearance order; a point given twice is kept once. A product holds no product: quantities that move together are a compound quantity. `[]` or no key is one point. A configuration inherits it from `[errand]`.

## `plot_points`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The swept quantities whose values make the pages: each combination is a batch, with a page per object, and the other swept quantities become its curves. Left out, every point is on one page. `[plot].sets` chooses batches by hand instead. A configuration inherits it from `[errand]`.

## `combine`

| Type | Default | Acceptable |
|---|---|---|
| list of strings or table | — | — |

The quantities a point's shards differ in, merged into the point: `append` (replicas of one process: statistics added, σ averaged; `events` divided among them) or `stack` (sub-processes: cross sections added, `events` each). Every append merges before any stack. `["replica"]` is `{ replica = "append" }` A configuration inherits it from `[errand]`.

## `shards`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 1 |

A plain split: the point run as this many shards of events ÷ shards each, appended (shard_events wins) A configuration inherits it from `[errand]`.

## `shard_events`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 1 |

A plain split: the point run as shards of this many events, ⌈events ÷ shard_events⌉ of them, appended. A configuration inherits it from `[errand]`.

## `spares`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 0 |

`events` stays what the merged point holds: `shard_events = 500_000` and `spares = 5` at 10M events run 25 shards and merge the first 20 complete, so a slow or stuck seed holds nothing. The shards must be of one size. Which were merged is recorded in merge.json; the dropped ones are chosen by run time, so compare once with `spares = 0` A configuration inherits it from `[errand]`.

## `stage_weights`

| Type | Default | Acceptable |
|---|---|---|
| table | `{'pre': 0.05, 'prepare': 0.05, 'points': 0.85, 'combine': 0.03, 'post': 0.03, 'stats': 0.02, 'plot': 0.02, 'report': 0.0, 'pack': 0.0, 'sync': 0.0}` | — |

How much of the watcher's run progress each stage is (design 31 · 04): pre .05, prepare .05 (the tools' prepare steps, in a Run that has some to make), points .85, combine .03, post .03, stats .02, plot .02, report, pack and sync 0. A key given replaces its default; a stage the configuration does not run is left out and the rest renormalise. Weights are ≥ 0 with a positive sum. Never part of an identity. A configuration inherits it from `[errand]`.

## `task_weights`

| Type | Default | Acceptable |
|---|---|---|
| table | `{'prep': 0.05, 'compute': 0.9, 'wrap': 0.05}` | — |

A task's progress is `prep` (half of it while preparing), then `compute` times its tools' fraction, then `wrap`, then done (design 31 · 04). Weights are ≥ 0 with a positive sum, and are taken as shares of it. Never part of an identity. A configuration inherits it from `[errand]`.

## `chain_weights`

| Type | Default | Acceptable |
|---|---|---|
| table | `{}` | — |

A group of tools running at once (joined by FIFOs) counts by its first listed tool's weight here; a tool not named weighs 1, or 0 when its folder says `flash_fast` (design 31 · 04). All 0: the groups count equally. Weights are ≥ 0. Never part of an identity. A configuration inherits it from `[errand]`.

## `before`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

The pre stage's tools, run once before every point (doc:chains), a list in the chain's form. A configuration writes them as its chain's first entry, `chain = [{ before = ["fetch"] }, "pythia"]`; this key is the same, every configuration's unless its chain or table says its own. A configuration inherits it from `[errand]`.

## `after`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

The post stage's tools, run once after every point (doc:chains), a list in the chain's form. A configuration writes them as its chain's last entry, `chain = ["pythia", { after = ["merge"] }]`; this key is the same, every configuration's unless its chain or table says its own. A configuration inherits it from `[errand]`.

## `generate_cards`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

Tool tables (names) whose cards and configs are made for the point although they do not run in it, for a program that runs them itself (an integrated program: Pythia and Rivet inside it); and `"<name>:<product>"` for a product made on demand (Herwig's `run`, Sherpa's `results`, MadGraph's `process`). The chain's tools are always in the context file, which every tool finds through `HEIMDALL_CONTEXT` A configuration inherits it from `[errand]`.

## `seed`

| Type | Default | Acceptable |
|---|---|---|
| string or integer | `"identity"` | `"identity"`, `"random"`, `"manual"`, at least 1 |

`"identity"`: from the generator's identity; `"random"`: drawn when the point runs; an integer: exactly that seed for every point; `"manual"`: a quantity gives each point its own (a replica, `to = { "pythia/seed" = true }`)

## `commands`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

Argv arrays run in each point's output folder before its tools, in order; output to the point's `prelim.log`; a nonzero exit fails the point. Placeholders: `{work}`, `{heimdall}`, `{out}`, `{res}`, `{file:<name>}`

# `[cfgs.<name>]`

[`extends`](#extends) · [`serial`](#serial-1) · [`prefix`](#prefix-1) · [`suffix`](#suffix-1) · [`name`](#name-1) · [`folder`](#folder) · [`title`](#title) · [`description`](#description-1) · [`mark`](#mark-1) · [`needs`](#needs) · [`events`](#events-1) · [`threads`](#threads-1) · [`library`](#library-1) · [`stages`](#stages-1) · [`draw`](#draw-1) · [`plot_from`](#plot_from-1) · [`points`](#points-1) · [`plot_points`](#plot_points-1) · [`combine`](#combine-1) · [`shards`](#shards-1) · [`shard_events`](#shard_events-1) · [`stage_weights`](#stage_weights-1) · [`task_weights`](#task_weights-1) · [`chain_weights`](#chain_weights-1) · [`spares`](#spares-1) · [`chain`](#chain-1) · [`generate_cards`](#generate_cards-1) · [`before`](#before-1) · [`after`](#after-1) · [`fixed`](#fixed) · [`vars`](#vars-1) · [`data`](#data) · [`slurm`](#slurm) · [`seed`](#seed-1) · [`local`](#local)

## `extends`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

Another configuration this one starts from (chains are followed; a circle is refused)

## `serial`

| Type | Default | Acceptable |
|---|---|---|
| integer or table | — | — |

- `"default"`: the layer below's value, as if left out

This configuration's `NN_`, over `[errand]`'s; left out in both, the runner numbers it.

## `prefix`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

- `"default"`: the layer below's value, as if left out

This configuration's appendixes before its folder, over `[errand]`'s (see [errand].prefix)

## `suffix`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

- `"default"`: the layer below's value, as if left out

This configuration's appendixes after its folder, over `[errand]`'s (see [errand].prefix)

## `name`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The errand folder above this configuration's Run: `<A>/<E>/NN_<folder>/`

## `folder`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The Run's folder name, after the serial: `NN_<folder>`; empty means the table key.

## `title`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The header line of the Run under `[errand].sweep_runs`: `run 02 - <title> -`

## `description`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

What the configuration is for.

## `mark`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The mark a job gives this configuration's Run (a letter or digit, then letters, digits, `.`, `_`, `+`, `-`; at most 40), unless `--mark` gives another or the Run already has one: a Run keeps its mark when it is run again, and `heimdall mark <A>/<E>/<R>` shows or changes it. `""` gives none over `[errand]`'s. Never part of a point's identity.

## `needs`

| Type | Default | Acceptable |
|---|---|---|
| string or list of strings or table | — | — |

Its Run starts once each named configuration's is `done`: every point complete, and its last launch ended done. `ended`: once that Run ended, however it did. `heimdall run` refuses while one is not, or with `--with-needs` runs it first. Several configurations run together (`sweep_runs`) go in the order this asks for, and one whose need failed is not started. Inherited by `extends`; `[]` is none. Never part of a point's identity: it says when, not what.

## `events`

| Type | Default | Acceptable |
|---|---|---|
| integer or list of integers | — | at least 1 |

- `"default"`: the layer below's value, as if left out

Required here if `[errand]` has none. A list is one configuration per count, `<name>_<count>` (`pdf_10k`), run in turn as `<name>`

## `threads`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 0 |

- `"default"`: the layer below's value, as if left out

`0` = every core.

## `library`

| Type | Default | Acceptable |
|---|---|---|
| true or false or string | — | `true`, `false`, `"fill_only"`, `"existing_only"` |

- `"default"`: the layer below's value, as if left out

As [errand].library, for this configuration: true, "fill_only", "existing_only", false.

## `stages`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

- `"default"`: the layer below's value, as if left out

As [errand].stages, for this configuration; without plots and stats, it draws and measures nothing.

## `draw`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

- `"default"`: the layer below's value, as if left out

As [errand].draw, for this configuration: the sets its Run draws.

## `plot_from`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

- `"default"`: the layer below's value, as if left out

As [errand].plot_from, for this configuration: the YODA products its pages and statistics read.

## `points`

| Type | Default | Acceptable |
|---|---|---|
| string or list or table | — | — |

The configuration's points, one expression: a quantity's name is all its values (`points = "pdf"`); a table is a product, every combination, the first key slowest (`{ pdf = "all", sqrts = ["low", "high"] }`); a list is a sum, its terms in turn (`[{ pdf = "lo" }, { pdf = "ct18", ptref = "all" }]`). A product's values are a value spec: `all`, a bundle, a tag, a glob, `"!tag"`, a value, `"#N"`, or a list of those. A quantity a term leaves out takes its fixed value, and with none the card's own; a point is named by every quantity the expression names, in first-appearance order; a point given twice is kept once. A product holds no product: quantities that move together are a compound quantity. `[]` or no key is one point.

## `plot_points`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

The swept quantities whose values make the pages: each combination is a batch, with a page per object, and the other swept quantities become its curves. Left out, every point is on one page. `[plot].sets` chooses batches by hand instead.

## `combine`

| Type | Default | Acceptable |
|---|---|---|
| list of strings or table | — | — |

The quantities a point's shards differ in, merged into the point: `append` (replicas of one process: statistics added, σ averaged; `events` divided among them) or `stack` (sub-processes: cross sections added, `events` each). Every append merges before any stack. `["replica"]` is `{ replica = "append" }`

## `shards`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 1 |

A plain split: the point run as this many shards of events ÷ shards each, appended (shard_events wins)

## `shard_events`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 1 |

A plain split: the point run as shards of this many events, ⌈events ÷ shard_events⌉ of them, appended.

## `stage_weights`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

- `"default"`: the layer below's value, as if left out

As [errand].stage_weights, for this configuration, key by key over the defaults.

## `task_weights`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

- `"default"`: the layer below's value, as if left out

As [errand].task_weights, for this configuration, key by key over the defaults.

## `chain_weights`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

- `"default"`: the layer below's value, as if left out

As [errand].chain_weights, for this configuration.

## `spares`

| Type | Default | Acceptable |
|---|---|---|
| integer | — | at least 0 |

A plain split's spare shards: this many more of the same size run beside its shards, and the first shards' count of them complete are merged, the rest stopped.

## `chain`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

Each entry is a tool table's name, or an array of names that run together as one group (one level only). Groups run in order: one starts when the previous succeeded and its products passed their checks. What a tool writes for a reader in its own group is a FIFO; for a later group, a file. `"@<quantity>"` is replaced, per point, by that quantity's value: a tool table's name or a piece of chain. Its first entry may be `{ before = [...] }`, tools run once before every point (the pre stage), and its last `{ after = [...] }`, once after them (the post stage). `[errand]`'s when left out.

## `generate_cards`

| Type | Default | Acceptable |
|---|---|---|
| list of strings | — | — |

Tool tables (names) whose cards and configs are made for the point although they do not run in it, for a program that runs them itself (an integrated program: Pythia and Rivet inside it); and `"<name>:<product>"` for a product made on demand (Herwig's `run`, Sherpa's `results`, MadGraph's `process`). The chain's tools are always in the context file, which every tool finds through `HEIMDALL_CONTEXT`

## `before`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

The pre stage's tools, run once before every point (doc:chains), a list in the chain's form. A configuration writes them as its chain's first entry, `chain = [{ before = ["fetch"] }, "pythia"]`; this key is the same.

## `after`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

The post stage's tools, run once after every point (doc:chains), a list in the chain's form. A configuration writes them as its chain's last entry, `chain = ["pythia", { after = ["merge"] }]`; this key is the same.

## `fixed`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

`{ quantity = "tag" }`: this configuration's fixed points, over each quantity's own `fixed`

## `vars`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Merged over `[file.vars]` for this configuration alone, before any `{var:…}` is replaced: a configuration may run other cards (`pythia_card = "../zeus/dis.cmnd"`), another analysis, another output, in the same file as the others. Only the configuration run, planned or drawn reads them.

## `data`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Replaces `[plot.data]` for this configuration: its pages' data, its plot document's, its statistics' reference, when it runs another analysis than the file's others.

## `slurm`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Merged over the errand file's `[slurm]`, key by key, for this configuration's jobs (a longer `time` for its many events, say); the same keys.

## `seed`

| Type | Default | Acceptable |
|---|---|---|
| string or integer | `"identity"` | `"identity"`, `"random"`, `"manual"`, at least 1 |

`"identity"`: from the generator's identity; `"random"`: drawn when the point runs; an integer: exactly that seed for every point; `"manual"`: a quantity gives each point its own (a replica, `to = { "pythia/seed" = true }`)

## `local`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

This configuration's [local] keys, over the errand file's (a direct run)

# `[quantities.<q>]`

[`shape`](#shape) · [`to`](#to) · [`gravity`](#gravity) · [`format`](#format) · [`description`](#description-2) · [`label`](#label) · [`bundles`](#bundles) · [`points`](#points-2) · [`fixed`](#fixed-1) · [`fields`](#fields)

## `shape`

| Type | Default | Acceptable |
|---|---|---|
| string or list | — | — |

The values' shape, in the vocabulary's grammar: `"pdg"`, `"float|int"`, `["float", "float"]`; checked when the TOML is read. For a quantity of your own (one the vocabulary, `framework/schemas/quantities.toml`, does not name); a vocabulary quantity has its own shape.

## `to`

| Type | Default | Acceptable |
|---|---|---|
| string or table | — | — |

Where the value goes: `{ pythia = "PDF:pSet" }` a native key per tool table or tool; `{ "rivet/photo_eic" = "R" }` an analysis option; `{ "pythia/seed" = true }` a replica; `{ "pythia/card" = true }` a card, or a list of cards, read in the order written after the table's own, the later winning. An entry with a `/` or `true` makes the entries the only consumers.

## `gravity`

| Type | Default | Acceptable |
|---|---|---|
| integer or table | — | — |

Where its lines stand in a card, among those that may move: an integer, or one per tool, `{ madgraph = 2, pythia = 0 }`; lower comes earlier, equal ones by name. Left out: the tool's own for that setting (its `tool.toml`'s `[card.gravity]`), else 0.

## `format`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

A Python format for the value: `"{}*GeV"`

## `description`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

What the quantity is.

## `label`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

The quantity's own label (round 40), in **LaTeX** as a point's label is (`'$p_T^{\mathrm{min}}$'`; TLatex refused with its LaTeX as the hint): shown wherever a reader sees the quantity (a page's fixed lines and key lines, an axis title, a derived axis's labels, the landscape's axes, the summary's groups), never where a user types it (folder and file names, tags, config keys, CSV cells, the terminal, `--plan`). Left out: the vocabulary's label (`schema/quantities.toml`), else its name. An axis title adds the vocabulary's unit, `label [unit]`, when the label does not hold it. In no identity: setting it reruns nothing.

## `bundles`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Named groups of values, for a set, `fixed` or `--points` to name: `lo = ["mstw", "nnpdf_*"]`, a list of specs (a tag, a glob, `"#N"`, a value, `"!tag"` leaving out), or `{ tags = [...], include = [...] }`, which takes the bundles it includes first, in the order named (`"all"` among them), then its tags; each value once. Refused, naming the bundle: a name that is `all` or a tag, an include naming no bundle of the quantity, bundles including each other, a bundle holding no value.

## `points`

| Type | Default | Acceptable |
|---|---|---|
| list | — | — |

The points, one row each: `{ tag, value, label, style }`; `value` is required, `tag` names the point's folder.

## `fixed`

| Type | Default | Acceptable |
|---|---|---|
| string or integer or number | — | — |

The point a configuration that does not vary the quantity takes: a tag, a value or `"#N"`

## `fields`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

A compound quantity: `{ <field> = <its binding> }`, each field a quantity of its own, its rows' values set together.

## A row of `points`

[`tag`](#tag) · [`value`](#value) · [`label`](#label-1) · [`style`](#style)

### `tag`

| Type | Default | Acceptable |
|---|---|---|
| string or integer or number | **required** | — |

A tag names the point's directory, `<quantity>_<tag>` in its name: keep it short and unique.

### `value`

| Type | Default | Acceptable |
|---|---|---|
| string or integer or number or true or false or list or table | — | — |

Scalars or arrays (an energy pair)

### `label`

| Type | Default | Acceptable |
|---|---|---|
| string | — | — |

Legend text, in **LaTeX** (`$e^-$`, `$\sqrt{s}$`), the one label language of every text an errand file gives a page: math in `$…$`, the rest text, where a bare `_` or `^` is the character (`"PDF4LHC21_40"`). A label written in ROOT's TLatex (`#sqrt{s}`, `p_{T}` with no `$`) is refused, with its LaTeX as the hint. `\_`, `\^` and `\#` also give the character, even before a brace; in TOML write them in single quotes, `'PDF4LHC21\_40'`, since in `"…"` a backslash starts a TOML escape.

### `style`

| Type | Default | Acceptable |
|---|---|---|
| table | — | — |

Its curves' look, `{ colour, alpha, line, width, fill, fill_alpha, fill_colour, fill_style, hatch_colour, hatch_alpha, hatch_width }`. `colour` is `"#rrggbb"`, or `"#rrggbbaa"` with an alpha, as every drawn colour is; `alpha` (0 to 1) is its line's, bars' and markers' opacity; `line` is `solid`, `dashed`, `dotted` or `dashdot`; `width` is in points. `fill` is `none`, `zero` (down to y = 0, refused on a log y axis) or `axis` (down to the frame's bottom), at `fill_alpha` (0 to 1) in `fill_colour` (the curve's colour when left out), drawn as `fill_style` says (`solid`, `outline`, `hatch:<pattern>` or `solid+hatch:<pattern>`, as `curves.fill_style`); a hatch in `hatch_colour` (the fill's when left out) at `hatch_alpha` (the line's when left out), its lines `hatch_width` points wide (`curves.hatch_width` when left out). An alpha is its own key; else the style's (`curves.alpha`, `curves.fill_alpha`, `curves.band_alpha`) where a layer above base.toml sets it; else the colour's `aa`; else base.toml's. A key left out, or `"default"`, is the style's; curves with no colour take the palette in turn, as mkhtml's take its cycle. A value keeps its look on every page, so a PDF is one colour throughout. With two curve axes, the later one's keys win.
