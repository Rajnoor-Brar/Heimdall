---
id: run-flow
summary: a run from command to pages: configuration then execution, planning, which Run, one point, scopes, points and shards at once, several runs, merged points, where each check lives
code: framework/runner/cli.py, framework/runner/configure.py, framework/runner/serials.py, framework/runner/execute.py, framework/runner/post.py, framework/runner/tools.py, framework/runner/cluster.py
---

# A run, from command to pages

## Configuration, then execution

A `heimdall run` is configured in the command typed and executed after (`runner/configure.py`, V331).
- **Configuration** (`configure.configure`) plans every configuration of the command, a sweep's whole, in this process, with what would refuse it (`session_plan.refusals`: `--stages pre` or `post` alone on a configuration with no such tools, `--restat` without `stats`, a pre stage its points need, a set serial's overwrite). A refusal leaves nothing: no worker, no entry, no `config/`. `--plan`, `--why` and `--show-config` configure and write nothing.
- **Acceptance** (`configure.commit`) writes each Run's `config/` (`record_snapshot.write_snapshot`, below) and its entry, live or queued, records the Run and its serial in the entry.
- **Execution**, in this process from the plans in hand (V337), or in a worker (`--worker <id> --configured <id>`, [live runs](live-runs.md)). A worker reads what configuration wrote, never today's `configs/` (`session_queue.from_configured`, V333): it opens its Run and plans into it (`args.into`: its serial kept, no baseline chosen again, no card read). A point whose identity is not the one recorded (a binary rebuilt, a base card edited in place) is not run: it fails at its start, cause `changed`, no tool blamed. An entry that names no Run with a snapshot executes from today's `configs/`.

## Planning writes nothing

`session_plan.build_plans`, returned as one `session_plan.Planned`:

1. **Load** (`config.load`): the file and its imports, `-D` applied to the raw table, then checked against the schema: sections, keys, types, figure rules, sweeps, `plot_points`, tool lists.
2. **Expand** (`sweep.points`): the grid of the axes, names from tags, unique names; `--points` picks.
3. **Plan the pre stage** (`post.plan_pre`), then **every point** (`tools.plan_point`): its chain with each `@<quantity>` replaced (`config_chain.resolve_chain`); the active quantities and consumers, each value in its tool's spelling; the interfaces and connection rules; each tool's card, config, prepare key and argv; the context file.
4. **Identity, then seeds**: [identity](identity.md). Then `tools_argv.finalise` writes seed lines into the cards.
5. **Cards checked** (`[checks] card`, Pythia's `App_PythiaCheck`) for a covering set of points only (`tools_check.covering_points`: the fewest holding every swept value, V329), so a line one value writes is refused before anything runs. Every other point has `PointPlan.card_checked = False` (no identity part) and its cards are read at its start (`execute._run_point`): a rejected line fails that point alone, cause `card`, naming the line and its source.
6. **Plot checks** (`plot_checks.validate`, `check_texts`, `check_figures`), then the combined and post plans.

With `--plan` it stops here. **Running** (`session.run_one`): the Run's `config/` (if acceptance has not written it), then the job's stages in order, `pre` to `report` ([stages](stages.md)). A pre failure stops the walk; the post stage runs only when every point is complete, because a merge or fit over a subset would look like the whole.

## Which Run

A configuration with an integer serial goes into that Run, refused on other inputs. One the runner numbers (no serial, or `serial = { auto_mode }`) goes into the Run of its **baseline** (`serials.baseline`: the sha256 of `serials.baseline_parts`: each tool the chain can run, its executable's sha256 and base cards, the fixed values, events, threads, seeds' type, the chain, `pre`, `post`, the swept quantities' names; [identity](identity.md)).

`serials.choose`, before the plan: the newest Run of the label (latest written `config/baseline.toml`, V326) with this baseline, when its points are the configuration's (`serial: 03_default has this baseline: its complete points are skipped`); with other points, the question (`serials.approve`, before the plan, V338; its answers in [errand-file](../guide/errand-file.md)); none, a new number (`append_last` the largest + 1, `occupy_first` the least free). The numbers taken are read by the folder's pattern (`config_model.name_pattern`), a serial in any place; a Run's own serial is read from its record, a folder's leading digits only for an older record. A configuration no serial names (`Configuration.numbered` false) has one Run and numbers nothing. Runs with no `baseline.toml` match nothing and are named once, to be run again. A point of the Run whose identity is not its `point.toml`'s runs again in place, said as `N point(s) changed inside 03_default`. `--why`, when nothing matches, names the nearest Run and its differing parts (`serials.nearest`).

`configure` carries the answer (`Configured.answer`) into the worker's argv with `--serial-seen` (`serials.seen`, a hash of the Run's point names at acceptance); a worker that finds the Run's `config/` holding other points at its start refuses, `serial: 03_default changed since it was configured` (V340). An `o` removes the dropped points at acceptance (`configure.remove_points`: its links or files, its `config/<name>/` and `points.json` line).

**What a Run was given**, its `config/` of inputs that two Runs compare by `diff -r`: [provenance](provenance.md).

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

`execute.run_point`, which first reads the point's completeness again under its lock: one another session completed meanwhile ends `held`, "completed in another session: skipped" (`--rerun` runs it).

1. **Prepare the directories:** write cards and configs; delete an old `.complete` and any product left over; make FIFOs fresh; touch agreed files; run `[prelim]` commands. `execute_prelim.prepare` is a point's first write.
2. **Prepare steps** ([caches](caches.md)).
3. **The groups, in order.** Each tool starts at once in its own process group, its stdout and stderr read from pipes, and for a standard-status tool its status pipe. The supervisor polls ([failures](failures.md)). After a group succeeds it **settles**: sidecars of generators that always make what they are asked, then count checks, then products renamed from `*.partial.*`.
4. **Record:** FIFOs removed, `provenance.json` written, `.complete` holding the identity written **last**.
5. **Tidy** (`_tidy`): the working folder keeps `cards/`, `config/`, tool logs and the lock, unless the run keeps `work`.

A failure stops the point: products keep partial names, no `.complete`, the working folder stays whole, and the run goes on to the next point.

## Points at once

`execute.run_points`: points not yet complete run `parallelism` at a time on a thread pool made for `Stopper.CEILING` (`heimdall-point` threads, started as points start; a run at 1 is a pool of one), each emitting to the run's event bus. It reads the cap (`Stopper.cap`) at every dispatch, so `heimdall runs -i N --jobs M` changes it while the run goes ([live runs](live-runs.md)). The main thread waits in half-second steps, so Ctrl-C gets in, and starts nothing more once a stop or pause is set (`Stopper.halted`). `"auto"` (`execute.auto_parallelism`) is the most points whose need, by the costliest point, fits the usable cores (`paths.usable_cores`: the affinity, or a Slurm job's CPUs): a point's busiest group needs Σ over its tables of ⌈P × instances × per-instance cores × `core_weight`⌉ at P points at once ([scale](../guide/scale.md)).

**Units.** What runs is units: each shard of a merged point not complete, with its own lock, `.complete`, attempts and library entry, and a merged point whose shards are all complete and that is not. The thread that completes a point's last shard merges it (`execute.merge_ready`), under the point's lock; `merge_left` merges what a worker left. Counts are of merged points; `parallelism` and `--jobs` cap the shards running at once.

Shared across points: the event bus and the views it feeds, and prepare cache entries (a lock per entry, `flock` on `<entry>.lock`, the `.prepared` stamp rechecked inside). A point waiting on an entry another fills polls both locks every `PREPARE_POLL` (1 s), so a stop ends its wait, the entry untouched; a pause waits on. The bus's writers (the journal, `run.jsonl`, the registry's recorder) each hand events on from a thread of their own (`events.Writer`), so a slow disk never holds the bus; a run's end drains them first.

## Several runs

`cmd_run` asks `Errand.runs(name)`: the named configuration; else `sweep_runs`'s list or every swept one in file order; else `[errand].run`. It plans all first, so a bad one means nothing runs.

With a terminal or `--detach` they are a queue of workers, one run each, the next waiting for the one before ([run queue](run-queue.md)). Otherwise they run in this process, one after another, each emitting through an `events.RunBus`; one whose planning fails at its turn gets a `not run` pair of events (`session.not_run`), so `watch.follow_file` never waits on it. There is one `Stopper`, which a stop or a pause reaches.

## On a cluster

No executor of its own ([slurm](../guide/slurm.md)). A submission is configured as a run is, `cluster.refusals` among its refusals, then accepted (its `config/`, its entry of kind `cluster`) before `sbatch`; a failed `sbatch` finishes the entry `not submitted: …` (V335). Each job runs `heimdall run <records>/<A>/<E>/<R> --as-configured --stages …` (`cluster.heimdall_run`), so it executes what was submitted. Processes on one tree never rename each other's temporary files: `fileio.write_atomic` and the card-check cache name theirs by process.

## Combine

`tools.units` groups the sweep's points that differ only in `combine`'s quantities into one merged point (a plain split, `shards`/`shard_events`, keeps the point's name). Each shard is planned by `tools.plan_point` as a point of its values and events, `<point>/shards/<tag>`; the merged point by `tools.plan_unit`, a chain of its merges, a group a level (every `append` before any `stack`), each a table `<table>.<mode>` of the producer's `[shard]` handler, then the groups that run once on the merged products. `--plan` prints the tree under it (`session_plan.tree_lines`), and the Run's points are the merged points. `merge.json` records the tree, each shard's and merge's count and σ, and which merged; an `append` whose count is not its inputs' sum fails the point (cause `count`). `quorum.py` merges a point's first N shards complete; its spares stop. `post.plan_combined` plans only an older Run's combined group.

## Where a check lives

| Check | Module |
|---|---|
| C1–C5, C12, C14, the figure rules | `config`, `paths` |
| C7, C8, C10 | `quantities`, `tools_argv._render` |
| C6, C9, C13 | `tools` |
| C11 | `sweep` |
| style, data, bands, figures, texts | `plot` |

Everything raises `HeimdallError`; nothing else prints error text.
