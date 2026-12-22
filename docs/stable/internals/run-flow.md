---
id: run-flow
summary: a run from command to pages: configuration then launch, planning, which Run, scopes, one point, points at once, several configurations, merged points, where each check lives
code: framework/core/cli/run.py, framework/core/execution, framework/core/tools/planning.py, framework/core/tools/serials.py, framework/core/tools/tools.py
---

# A run, from command to pages

## Configuration, then the launch

`heimdall run` (`core/cli/run.py`) plans in the command typed; the Run's staff works after it ([live runs](live-runs.md)). `initiator.initiate` goes in steps, each of its files written whole and renamed in, so a launch stopped between two steps leaves the Run as it was, or with a step's whole result:

1. **Configure:** the plan below, with everything that would refuse it (`planning.refusals`), and the check that no launch of this Run is live. A refusal has written nothing.
2. **`configs/`:** the Run's inputs ([provenance](provenance.md)), staged beside the last launch's and renamed in; library points linked.
3. **The graph:** `graph.build`, a task a unit not complete ([run-queue](run-queue.md)).
4. **`live/work.db`:** the graph written into a copy of the last launch's, its history kept.
5. **The launch's `begin` line** in `logs/attempts.jsonl`; one that began and never ended is closed `lost`.
6. **Keys**, for a launch whose staff talks over a network.

Then the overseer is started, or submitted, and the command follows it. `--plan`, `--why` and `--show-config` stop after step 1.

The staff plans the Run again from its own `configs/`, never from today's files. A point whose identity is then not the one planned (a binary rebuilt, a base card edited in place) is not run: cause `changed`, no tool blamed.

## Planning writes nothing

`planning.build_plans`, returned as one `planning.Planned`:

1. **Load** (`config.load`): the file and its imports, `-D` applied to the raw table, then checked against the schema: sections, keys, types, figure rules, sweeps, `plot_points`, tool lists.
2. **Expand** (`sweep.points`): the grid of the axes, names from tags, unique names; `--points` picks.
3. **Plan the pre stage** (`post.plan_pre`), then **every point** (`tools.plan_point`): its chain with each `@<quantity>` replaced (`config_chain.resolve_chain`); the active quantities and consumers, each value in its tool's spelling; the interfaces and connection rules; each tool's card, config, prepare key and argv; the context file.
4. **Identity, then seeds**: [identity](identity.md). Then `tools_argv.finalise` writes seed lines into the cards.
5. **Cards checked** (`[checks] card`, Pythia's `App_PythiaCheck`) for a covering set of points only (`tools_check.covering_points`: the fewest holding every swept value, V329), so a line one value writes is refused before anything runs. Every other point has `PointPlan.card_checked = False` (no identity part) and its cards are read at its start (`point.checked`): a rejected line fails that point alone, cause `card`, naming the line and its source.
6. **Plot checks** (`plot_checks.validate`, `check_texts`, `check_figures`), then the combined and post plans.

What runs then, and in what order: [stages](stages.md).

## Which Run

A configuration with an integer serial goes into that Run, refused on other inputs. One the runner numbers (no serial, or `serial = { auto_mode }`) goes into the Run of its **baseline** (`serials.baseline`: the sha256 of `serials.baseline_parts`: each tool the chain can run, its executable's sha256 and base cards, the fixed values, events, threads, seeds' type, the chain, `pre`, `post`, the swept quantities' names; [identity](identity.md)).

`serials.choose`, before the plan: the newest Run of the label (latest written `config/baseline.toml`, V326) with this baseline, when its points are the configuration's (`serial: 03_default has this baseline: its complete points are skipped`); with other points, the question (`serials.approve`, before the plan, V338; its answers in [errand-file](../guide/errand-file.md)); none, a new number (`append_last` the largest + 1, `occupy_first` the least free).

The numbers taken are read by the folder's pattern (`config_model.name_pattern`), a serial in any place; a Run's own serial is read from its record, a folder's leading digits only for an older record. A configuration no serial names (`Configuration.numbered` false) has one Run and numbers nothing. Runs with no `baseline.toml` match nothing and are named once, to be run again.

A point of the Run whose identity is not its `point.toml`'s runs again in place, said as `N point(s) changed inside 03_default`. `--why`, when nothing matches, names the nearest Run and its differing parts (`serials.nearest`).

The answer `o` takes the points the configuration no longer has out of the Run as the launch writes (`initiator.remove_points`): a library point's links, else its folders.

**What a Run was given**, its `configs/` of inputs that two Runs compare by `diff -r`: [provenance](provenance.md).

## Scopes

| Scope | What runs | Configured by |
|---|---|---|
| per run, once | load, expand, plan, checks | `[file]`, `[errand]` |
| **pre**, once before every point | a download, a shared build; its identity is in theirs | the chain's `{ before }` |
| **per point** | `[prelim]`, prepare steps, then the chain's groups | `chain` |
| **per shard**, a point split | the chain up to its last group with a `[shard]` tool, as a point | `combine`, `shards`, `shard_events` |
| **merged point**, once its shards are complete | its merges, then what runs once on the merged products | `combine` |
| **post**, once after every point | merges, fits, any statistics; handed `points.json` | the chain's `{ after }` |
| **stats**, then **plot** | the stat sets' numbers, then the pages | `[stats]`, `[plot]` |

## One point

A worker's course through one unit (`core/execution/worker.py`, `point.py`), its phases as the views name them:

1. **`prep`:** its lock taken without waiting; held by another launch, the task goes back as `busy`. Cards and configs written, an old `.complete` and any product left over deleted, FIFOs made fresh, agreed files touched, `[prelim]` commands run, then its prepare steps ([caches](caches.md)).
2. **`compute`:** the groups in order. Each tool starts at once in its own process group, its output and its status read from pipes ([events](events.md)), and is watched ([failures](failures.md)). After a group succeeds it **settles**: sidecars of generators that always make what they are asked, then count checks, then products renamed from `*.partial.*`.
3. **`wrap`:** `merge.json` for a merged point, `provenance.json`; the outcome is offered to the overseer.
4. **`commit`:** allowed, `identity.json` and then `.complete` are written, **last**, each on disk before the next. Refused, since another worker holds the task now, nothing more is written.

The folder then keeps its cards, configs and outcome, unless the run keeps `work`. A failure leaves it whole: products keep their partial names, and there is no `.complete`. The other points go on.

## Points at once

What runs is **units**: a point, or each shard of a merged one, with its own folder, lock, `.complete` and library entry; and the merge, once its shards are done.

- **On one machine** the overseer's own foreman has a number of workers: `[local] workers`, or for `"auto"`, the default, the most units whose need fits `[local] cores` (`sizing.auto_parallelism`, by the costliest: its busiest group's Σ over tables of ⌈units × instances × cores each × `core_weight`⌉). [scale](../guide/scale.md) says how to set it.
- **On a cluster** each foreman's job has as many workers as its CPUs hold.
- **Two units that need one prepare entry** take turns by its lock, and the second finds it made.

## Several configurations

`Errand.runs(name)`: the named configuration; else `[errand] sweep_runs`'s, or every one of an events list; else `[errand] run`. All are planned first, so a bad one means nothing runs. Then each gets its Run's `configs/` and graph at once, and they run one after another: on one machine by the command typed, or by a process of its own with `--detach` (`core/execution/chain.py`); on a cluster each overseer's job waits for the one before to end, however it ends.

## On a cluster

`--with slurm`: the overseer is a small job, which submits foremen of the sizes `[slurm] mix` names, as tasks want them, and hands over to a successor before its own time ends ([live runs](live-runs.md), [slurm](../guide/slurm.md)). A task no foreman's job could hold is refused in step 1. Processes on one tree never rename each other's temporary files: `fileio.write_atomic` names each by its process.

## Combine

`tools.units` groups the sweep's points that differ only in `combine`'s quantities into one merged point (a plain split, `shards`/`shard_events`, keeps the point's name).

Each shard is planned by `tools.plan_point` as a point of its values and events, `<point>/shards/<tag>`; the merged point by `tools.plan_unit`, a chain of its merges, a group a level (every `append` before any `stack`), each a table `<table>.<mode>` of the producer's `[shard]` handler, then the groups that run once on the merged products.

`--plan` prints the tree under it (`printers/plan.tree_lines`), and the Run's points are the merged points. `merge.json` records the tree, each shard's and merge's count and σ, and which merged; an `append` whose count is not its inputs' sum fails the point (cause `count`). `execution/quorum.py` merges a point's first N shards complete; its spares stop.

## Where a check lives

| Check | Module |
|---|---|
| C1–C5, C12, C14, the figure rules | `config`, `paths` |
| C7, C8, C10 | `quantities`, `tools_argv._render` |
| C6, C9, C13 | `tools` |
| C11 | `sweep` |
| style, data, bands, figures, texts | `plot` |

Everything raises `HeimdallError`; nothing else prints error text.
