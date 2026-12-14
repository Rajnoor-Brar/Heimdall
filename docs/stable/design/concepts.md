---
id: concepts
summary: the ideas under Heimdall, away from its keys: a study as points in a space, identity as memory, a page as an argument, a loss as a verdict, a look as layers
---

# The ideas

This page explains what Heimdall is trying to be, not how to drive it. Each idea comes with the question it answers, how Heimdall answers it, and where the mechanics live. None of it needs physics: replace "generator" with any program that turns settings into numbers, and the ideas still hold.

**On this page:** [A study is a space](#a-study-is-a-space) · [A point is a process chain](#a-point-is-a-process-chain) · [Identity is memory](#identity-is-memory) · [Randomness is named](#randomness-is-named) · [Measuring is not drawing](#measuring-is-not-drawing) · [A page is an argument](#a-page-is-an-argument) · [A loss is a verdict with its reasons](#a-loss-is-a-verdict-with-its-reasons) · [A look is layers](#a-look-is-layers) · [Refusal is a feature](#refusal-is-a-feature) · [Where the files live, and why](#where-the-files-live-and-why)

## A study is a space

*How do I say "try these values" without writing a loop?*

- A **quantity** is an axis: a named setting with a few tagged values (`pt0ref`: 1.9, 2.2, 2.5, 2.8).
- A **point** is one place in the space: one value of each varied quantity, every other quantity at its fixed value.
- A **configuration** chooses which places to visit. A product (`{ a = "all", b = "all" }`) is a grid, a list is chosen rows, and both can be summed. Quantities that must move together are one quantity whose values set several things.
- The study is the set of points; adding a value adds points and leaves the existing ones alone.

This is why a sweep, a grid, a scan of one variable against a fixed background, and a hand-picked list are one mechanism. Mechanics: [sweeps](../guide/sweeps.md); a whole example: [sweep](../examples/sweep.md).

## A point is a process chain

*What runs at one point, and who owns what?*

- Each tool is a separate **process** with its own native input file (its card) and its own log. Heimdall never runs a tool inside itself.
- A **chain** is groups of tools in order. Tools in one group run together and stream into each other; a later group reads finished files.
- A quantity reaches a tool by rendering a line into that tool's card, in the tool's own language. The physics stays in the card you would write by hand.
- The runner plans, checks and supervises. It decides; the tools compute.

What it buys: a tool you trust behaves exactly as it does by hand, and any executable joins a chain. What it costs: one serialisation per hop, and no shared dialect across tools. The trade is argued in [principles](principles.md). Mechanics: [chains](../guide/chains.md), [programs](../guide/programs.md).

## Identity is memory

*How does a rerun know what it already did?*

- Every point has an **identity**: a hash of everything that decides its result. That covers the final cards, the binaries' hashes, the event count, the threads, the chain's shape and the seed rule.
- A name, a folder and a plot setting are **not** part of it. Renaming a point or restyling a page reruns nothing.
- A point is complete when its marker holds today's identity. A rerun of an unchanged study does nothing; a changed one reruns exactly the points whose identity moved.
- Two studies that ask for the same physics get the same identity, so a shared **points library** runs it once for both.
- What a point finishes is written under a partial name first and renamed once its checks pass. A half-written result is never mistaken for a finished one.

The consequence to remember: rebuilding a binary changes its hash, so every point that used it runs again. Mechanics: [identity](../internals/identity.md), [outputs](../guide/outputs.md#the-points-library).

## Randomness is named

*If two points differ, is it the setting or the dice?*

- By default a point's seed follows its **generator set-up**, not its name or its analysis. One set-up gives the same events in any configuration, so two analyses of it compare event for event.
- Points of one plan never share seeds, so their statistical noise is independent.
- A fixed integer or `"random"` are there when you want them, and every seed used is recorded so any point can be repeated.
- More events come from **copies** (one tool split across processes), **shards** (one point split into parts and merged) or **seeds** as a combined quantity (replicas appended). Each is a way of buying statistics without changing what a point means.

Mechanics: [scale](../guide/scale.md); an example: [scale](../examples/scale.md).

## Measuring is not drawing

*Why are there pages and, separately, numbers?*

- **Drawing** turns histograms into pages. It reads one file, the Run's plot document (`plot.toml`), and nothing else, so a copied folder draws anywhere.
- **Measuring** compares each point's curves with data or with a reference point, and writes metrics: compatibility, normalisation, shape, trend, local defects, integrity.
- Both are downstream of the points, outside their identity. A new look or a new metric never reruns a point.
- They are separate because they answer different questions: drawing asks "what does it look like?" and measuring asks "how far is it?". Either can be off while the other runs.

Mechanics: [plots](../guide/plots.md), [plots-statistics](../guide/plots-statistics.md), [metrics](../guide/metrics.md).

## A page is an argument

*What makes a comparison page honest?*

- A **page** shows one observable for one batch: the points that share every value but the ones shown as curves.
- Which quantity becomes the page and which becomes the curve is a choice. A **plot set** names that choice, and different sets of one Run argue different things from the same points.
- A **figure** is a recipe for pages one batch cannot make: configurations side by side, a new object derived from two, one number per point drawn against a quantity, pages tiled into one sheet. Several Runs' points share a page through a set declared across them.
- Data are drawn only through an explicit map. A curve is never matched to data by a guess, because a plausible wrong match is worse than none.

Mechanics: [plots-sets](../guide/plots-sets.md), [plots-figures](../guide/plots-figures.md), [plots-across](../guide/plots-across.md); files Heimdall did not make: [plot any files](../examples/plot-any-files.md).

## A loss is a verdict with its reasons

*Which point fits best, and can I believe it?*

- Each metric's value becomes a **cost** against two fixed thresholds, *good* and *bad*. Costs are averaged into an observable's loss, and observables into a point's loss.
- Fixed thresholds make a point's loss its own: adding or removing other points does not move it. Pool-relative costs exist, opt in, and say so.
- Every shown number carries its **method record**: which costs, which means, which weights, which gates. A leaderboard without its method is a claim without its proof.
- A loss ranks; it is not a probability. Where a probability is wanted, p-value combinations are available and are named as such.

Mechanics: [ranking](../guide/ranking.md), [rank](../guide/rank.md); an example: [rank](../examples/rank.md).

## A look is layers

*How do I change how pages look, once, for everything?*

- A page starts from one base look, and each layer above names only what it changes, the last winning: the machine's house style, the work dir's, a style file beside an errand, the errand's own `[plot]`, then a set's and a figure's.
- A key that does not exist in the base is refused with the keys that do. A misspelt colour never silently does nothing.
- Statistics' drawings have their own base look, laid over by the house style files' `[stats]` tables and two keys of the errand's `[stats]`, never by a style file.
- A Run keeps the look it was first drawn with until it is told to take a new one. A finished Run's pages do not change under it.

Mechanics: [plots-style](../guide/plots-style.md); every key: [style settings](../../reference/settings/style.md), [stats look](../../reference/settings/stats-look.md); an example: [looks](../examples/looks.md).

## Refusal is a feature

*Why does Heimdall say no so often?*

- Every check runs **before** any process starts: connections between tools, a quantity nobody consumes, a data map that matches nothing, a key no layer knows.
- A refusal names the file, the key and what to do. A sixteen-point sweep never fails at point nine on a typo.
- Inference is refused where a wrong guess looks right: which tool a quantity is for, which data a curve compares with, units.

What it costs is a few more lines to write. What is refused on purpose: [refused](refused.md). Reading a refusal: [validation](../guide/validation.md), [failures](../guide/failures.md).

## Where the files live, and why

| Place | Holds | Why apart |
|---|---|---|
| **Heimdall** (`$HEIMDALL`) | what is authored: the runner, tool folders, presets, recipes | it is code, under version control |
| **Himinbjorg** (`$HIMINBJORG`) | what a machine built and keeps: the stack, apps, images, `machine.toml`, the list of runs | it is costly to make and belongs to one machine |
| a **work dir** | your study: configs, modules, results, records | it is yours, and many can share one machine |

The split lets one checkout serve many studies and one study move between machines. Mechanics: [paths](../guide/paths.md), [the model](../start/model.md); the words: [glossary](glossary.md).
