# Heimdall's docs

| You are | Start at |
|---|---|
| **using** Heimdall on a project | [the model](stable/start/model.md), [a first run](stable/start/first-run.md), [every day](stable/start/everyday.md), then [an example](#i-want-to) close to yours |
| **looking up a setting**: its type, default, values, effect | `heimdall utils explain <key>`, `heimdall docs`, or [`reference/`](#every-key-and-command) |
| **setting up** a machine, the stack, a cluster | [a fresh machine](stable/setup/fresh-machine.md), [the stack](stable/setup/stack.md), [a cluster](stable/setup/cluster.md) |
| **developing** Heimdall | [layout](stable/internals/layout.md), [the runner](stable/internals/runner.md), [a run, end to end](stable/internals/run-flow.md), [the ideas](stable/design/concepts.md), [decisions](stable/design/principles.md) |
| **an AI in a work dir** | `heimdall utils context` |
| **an AI working on Heimdall** | [AGENTS.md](../AGENTS.md), [rules](rules/invariants.md), then [MAP.md](MAP.md) |

[docs.html](docs.html) browses these pages in a browser, with search. `heimdall docs` opens all of this as one searchable page: settings, pages by reader, and a graph of pages, code and decisions.

## I want to

Each example is a whole scenario, its files run or planned as written; each guide owns one subject in full.

| I want to | Example | Guide |
|---|---|---|
| vary a setting over values and compare with data | [sweep](stable/examples/sweep.md) | [sweeps](stable/guide/sweeps.md), [errand file](stable/guide/errand-file.md) |
| run more events: copies, shards, seeds, points at once | [scale](stable/examples/scale.md) | [scale](stable/guide/scale.md) |
| run on a Slurm cluster | [slurm](stable/examples/slurm.md) | [slurm](stable/guide/slurm.md), [cluster setup](stable/setup/cluster.md) |
| make an Apptainer image, or run a site from one | [image](stable/examples/image.md) | [images](stable/setup/images.md), [updates](stable/setup/updates.md) |
| drive another machine from this one | [slurm](stable/examples/slurm.md#getting-the-results-home) | [sites](stable/guide/sites.md) |
| draw YODA or ROOT files Heimdall did not make | [plot any files](stable/examples/plot-any-files.md) | [overlay](stable/guide/overlay.md), [plots](stable/guide/plots.md) |
| restyle pages for a paper or a talk | [looks](stable/examples/looks.md) | [plots-style](stable/guide/plots-style.md), [plots-curves](stable/guide/plots-curves.md) |
| choose pages, curves, sets and figures | | [plots](stable/guide/plots.md), [plots-sets](stable/guide/plots-sets.md), [plots-figures](stable/guide/plots-figures.md), [plots-across](stable/guide/plots-across.md) |
| find which point fits the data best | [rank](stable/examples/rank.md) | [plots-statistics](stable/guide/plots-statistics.md), [ranking](stable/guide/ranking.md), [metrics](stable/guide/metrics.md) |
| hand round a PDF of pages and numbers | [rank](stable/examples/rank.md#a-report) | [reports](stable/guide/reports.md), [plots-summary](stable/guide/plots-summary.md) |
| chain other tools: Herwig, Sherpa, MadGraph, Delphes | | [chains](stable/guide/chains.md), [tools](stable/tools/overview.md) |
| run a program of my own in a chain | | [programs](stable/guide/programs.md) |
| follow, stop or rerun a run | | [watching](stable/guide/watching.md), [failures](stable/guide/failures.md) |
| know where files went, and what may be deleted | | [outputs](stable/guide/outputs.md), [paths](stable/guide/paths.md), [housekeeping](stable/guide/housekeeping.md) |
| know why a plan was refused | | [validation](stable/guide/validation.md), [failures](stable/guide/failures.md) |

## Every key and command

Generated from the code; never edited by hand.

| What | Page |
|---|---|
| every command and flag | [commands](reference/commands.md) |
| an errand file's keys | [errand](reference/settings/errand.md), [tools](reference/settings/tools.md), [plot, stats, ranking](reference/settings/plot.md), [report](reference/settings/report.md), [slurm](reference/settings/cluster.md) |
| a look: pages, then statistics' drawings | [style](reference/settings/style.md), [stats look](reference/settings/stats-look.md), [colour maps](reference/colormaps.md) |
| a work dir's `heimdall.toml`, a machine's `machine.toml` | [files](reference/files.md) |
| the stack build's settings | [stack](reference/settings/stack.md) |
| statistics' views, documents' keys | [views](reference/views.md), [documents](reference/documents.md) |
| every key on one line, for grep | [keys](reference/keys.md) |

## How the docs work

| Folder | Holds | Changes |
|---|---|---|
| `rules/` | what binds: invariants, how to write, how work and live docs go | on the developer's word |
| `reference/`, `client/`, `MAP.md` | generated from the code | never by hand: `heimdall utils build --framework docs` |
| `stable/` | crystallised knowledge, by subject: `start/`, `examples/`, `guide/`, `tools/`, `setup/`, `internals/`, `design/` | only when crystallising |
| `live/` | what changed since the last crystallise; it wins over `stable/` | as work lands |

On a conflict: code, then generated, then live, then stable, then plans. One fact has one owner, and `tests/runner/test_docs.py` holds what it can. Rules: [writing](rules/writing.md), [work](rules/work.md).

The old manual is at git tag `docs/pre-rebuild`. Pending work: [.plans/Issues.md](../.plans/Issues.md); what the developer has still to read: [.plans/Notes.md](../.plans/Notes.md).
