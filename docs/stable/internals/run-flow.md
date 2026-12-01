---
id: run-flow
summary: a run from command to pages: configuration then execution, planning, which Run, one point, scopes, points at once, several runs, combine, and where each check lives
code: framework/runner/cli.py, framework/runner/configure.py, framework/runner/serials.py, framework/runner/execute.py, framework/runner/post.py, framework/runner/tools.py, framework/runner/cluster.py
---

# A run, from command to pages

## Configuration, then execution

A `heimdall run` is configured in the command typed and executed after (`runner/configure.py`, V331).
- **Configuration** (`configure.configure`) plans every configuration of the command, a sweep's whole, in this process, with what would refuse it (`session_plan.refusals`: `--stages pre` or `post` alone on a configuration with no such tools, `--restat` without `stats`, a pre stage its points need, a set serial's overwrite), each said as `configuring <A>/<E> · <key>: N point(s) … T s`. A refusal leaves nothing: no worker, no entry, no `config/`. `--plan`, `--why` and `--show-config` configure and write nothing.
- **Acceptance** (`configure.commit`) writes each Run's `config/` (`record_snapshot.write_snapshot`, below) and its entry, live or queued, records the Run and its serial in the entry, and says `configured: <A>/<E>/<R> (N to run, M complete) · [N] <id>`.
- **Execution**, in this process from the plans in hand (V337), or in a worker (`--worker <id> --configured <id>`, [live runs](live-runs.md)). A worker reads what configuration wrote, never today's `configs/` (`session_queue.from_configured`, V333): it opens its Run as `heimdall run <A>/<E>/<R>` does, says `executing what was configured: <A>/<E>/<R>`, and plans into it (`args.into`: its serial kept, no baseline chosen again, no card read). A point whose identity is not the one recorded (a binary rebuilt, a base card edited in place) is not run: it fails at its start, cause `changed`, `inputs changed since configuration: heimdall run <config> configures it again`, no tool blamed. An entry that names no Run with a snapshot executes from today's `configs/`.

## Planning writes nothing

`session_plan.build_plans`, returned as one `session_plan.Planned`:

1. **Load** (`config.load`): the file and its imports, `-D` applied to the raw table, then checked against the schema: sections, keys, types, figure rules, sweeps, `plot_points`, tool lists.
2. **Expand** (`sweep.points`): the grid of the axes, names from tags, unique names; `--points` picks.
3. **Plan the pre stage** (`post.plan_pre`), then **every point** (`tools.plan_point`): its chain with each `@<quantity>` replaced (`config_chain.resolve_chain`); the active quantities and consumers, each value in its tool's spelling; the interfaces and connection rules; each tool's card, config, prepare key and argv; the context file.
4. **Identity, then seeds**: [identity](identity.md). Then `tools_argv.finalise` writes seed lines into the cards.
5. **Cards checked** (`[checks] card`, Pythia's `App_PythiaCheck`) for a covering set of points only (`tools_check.covering_points`: the fewest, chosen greedily, whose values hold every value of every swept quantity, V329), so a line one value writes is refused before anything runs. Every other point has `PointPlan.card_checked = False` (kept in its `config/<point>/point.toml`, no identity part) and its cards are read at its start (`execute._run_point`): a rejected line fails that point alone, cause `card`, naming the line and its source.
6. **Plot checks** (`plot_checks.validate`, `check_texts`, `check_figures`), then the combined and post plans.

With `--plan` it stops here. **Running** (`session.run_one`): the Run's `config/` (if acceptance has not written it), then the job's stages in order, `pre` to `report` ([stages](stages.md)). A pre failure stops the walk; the post stage runs only when every point is complete, because a merge or fit over a subset would look like the whole.

## Which Run

A configuration with an integer serial goes into that Run, refused on other inputs. One the runner numbers (no serial, or `serial = { auto_mode }`) goes into the Run of its **baseline** (`serials.baseline`: the sha256 of `serials.baseline_parts`, what every point is given before its own values: each tool the chain can run, its executable's sha256 and base cards, the fixed values, events, threads, seeds' type, the chain, `pre`, `post`, the swept quantities' names; no swept value, no `[plot]`, `[stats]` or `[report]`). The baseline is no point's identity: nothing reruns for it.

`serials.choose`, before the plan: the newest Run of the label (latest written `config/baseline.toml`, V326) with this baseline, when its points are the configuration's (`serial: 03_default has this baseline: its complete points are skipped`); with other points, the question (`serials.approve`, asked in `build_plans` before the plan, so the plan is the answer's, V338; its answers in [errand-file](../guide/errand-file.md)); none, a new number (`append_last` the largest + 1, `occupy_first` the least free, 01 when none). The numbers taken are read by the folder's pattern (`config_model.name_pattern`: the appendixes' other tags literal, the serial two digits or more), so a serial in any place of the name is found; the serial itself is read from the record (points.json, the `run started` event), a folder's leading digits only for a record older than that field. A configuration no serial names (`Configuration.numbered` false) has one Run and numbers nothing. Runs with no `baseline.toml` match nothing and are named once, to be run again. A point of the Run whose identity is not its `point.toml`'s runs again in place, said as `N point(s) changed inside 03_default`. `--why`, when nothing matches, names the nearest Run and its differing parts (`serials.nearest`).

`configure` carries the answer (`Configured.answer`) into the worker's argv with `--serial-seen` (the first 16 hex of the sha256 of the Run's point names at acceptance, `serials.seen`); a worker that finds the Run's `config/` holding other points at its start refuses, `serial: 03_default changed since it was configured` (V340). An `o` removes the dropped points at acceptance (`configure.remove_points`: a pooled point's links, a Run's own point's records, results and logs, its `config/<name>/` and `points.json` line).

**What a Run was given** (`record_snapshot.write_given`, inside `write_snapshot`, before any link and any point): `records/<A>/<E>/<R>/config/` beside the snapshot holds `baseline.toml` (`sha256`, `parts`), `<tag>.base.<ext>` (each tool's base cards merged), and a folder a point (and `pre/`, `post/`, a combined group's): `point.toml` (`name`, `index`, `identity`, `library` when pooled, `seed`, `card_checked`; `[values]` its swept values, `[writes.<tag>]` the card lines they wrote (V325), `[given.<tag>]` the rest of the tool's parts, `runner_lines` among them) and each tool's final card and config. Inputs only, files never links, so two Runs compare by `diff -r` of `config/`. A point named as the Assignment, `snapshot`, `baseline`, `pre`, `post` or `<tag>.base` is refused.

## Scopes

| Scope | What runs | Configured by |
|---|---|---|
| per run, once | load, expand, plan, checks | `[file]`, `[errand]` |
| **pre**, once before every point | a download, a shared build; its identity is in theirs | `pre` |
| **per point** | `[prelim]`, prepare steps, then the chain's groups | `chain` |
| **combined**, once per group | the merge of points differing only in `combine`'s quantities | `combine` |
| **post**, once after every point | merges, fits, any statistics; handed `points.json` | `post` |
| **plot**, once, last | the pages | `[plot]` |

## One point

`execute.run_point`:

1. **Prepare the directories:** write cards and configs; delete an old `.complete` and any product left over; make FIFOs fresh; touch agreed files; run `[prelim]` commands. `execute_prelim.prepare` is a point's first write.
2. **Prepare steps** ([caches](caches.md)).
3. **The groups, in order.** Each tool starts at once in its own process group, its stdout and stderr read from pipes, and for a standard-status tool its status pipe. The supervisor polls ([failures](failures.md)). After a group succeeds it **settles**: sidecars of generators that always make what they are asked, then count checks, then products renamed from `*.partial.*`.
4. **Record:** FIFOs removed, `provenance.json` written, `.complete` holding the identity written **last**.
5. **Tidy** (`_tidy`): the working folder keeps `cards/`, `config/`, tool logs and the lock, unless the run keeps `work`.

A failure stops the point: products keep partial names, no `.complete`, the working folder stays whole, and the run goes on to the next point.

## Points at once

`execute.run_points`: points not yet complete run `parallelism` at a time on a thread pool made for `Stopper.CEILING` (`heimdall-point` threads, started as points start; a run at 1 is a pool of one), each emitting to the run's event bus. It reads the cap (`Stopper.cap`) at every dispatch, so `heimdall runs -i N --jobs M` changes it while the run goes ([live runs](live-runs.md)). The main thread waits in half-second steps, so Ctrl-C gets in, and starts nothing more once a stop or pause is set (`Stopper.halted`). `"auto"` is `os.cpu_count() //` the costliest point's cores (`execute.auto_parallelism`).

Shared across points: the event bus and the views it feeds, and prepare cache entries (a lock per entry, `flock` on `<entry>.lock`, the `.prepared` stamp rechecked inside).

## Several runs

`cmd_run` asks `Errand.runs(name)`: the named configuration; else `sweep_runs`'s list or every swept one in file order; else `[errand].run`. It plans all first, so a bad one means nothing runs.

With a terminal or `--detach` they are a queue of workers, one run each, the next waiting for the one before ([run queue](run-queue.md)). Otherwise they run in this process, one after another, each emitting through an `events.RunBus`; one whose planning fails at its turn gets a `not run` pair of events (`session.not_run`), so `watch.follow_file` never waits on it. There is one `Stopper`, which a stop or a pause reaches.

## On a cluster

No executor of its own ([cluster](../setup/cluster.md)). A submission is configured as a run is (its refusals first: `refuse_overwrites`, `cluster.refusals`: no `sbatch`, the last submission's jobs still going), then accepted (its `config/`, its entry of kind `cluster`) before `sbatch`; a failed `sbatch` finishes the entry `not submitted: …` (V335). Each job runs `heimdall run <records>/<A>/<E>/<R> --as-configured --stages …` (`cluster.heimdall_run`), so it executes what was submitted. A job rechecks its own cards unless the submission kept `cache`. Processes on one tree never rename each other's temporary files: `record.write_atomic` and the card-check cache name theirs by process.

## Combine

`post.plan_combined` plans one stage per group of points differing only in `combine`'s quantities, as `post.plan` plans post: a `Tool` of the `merge` folder, `upstream` set to members' identities, `Point.stage = "combined"`. The plot stage draws the groups as it draws points.

## Where a check lives

| Check | Module |
|---|---|
| C1–C5, C12, C14, the figure rules | `config`, `paths` |
| C7, C8, C10 | `quantities`, `tools_argv._render` |
| C6, C9, C13 | `tools` |
| C11 | `sweep` |
| style, data, bands, figures, texts | `plot` |

Everything raises `HeimdallError`; nothing else prints error text.
