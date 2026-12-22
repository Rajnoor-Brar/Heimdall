---
id: example-looks
summary: pages for a paper or a talk: the house look for every study, a style file for one errand, one Run restyled alone, stats' own look, and checking what a page will look like
code: framework/plots/plot_style.py, framework/schemas/style/base.toml
---

# Pages for a paper or a talk

The [sweep](sweep.md)'s pages, restyled three ways: for every study on the machine, for one errand file, and for one Run alone. A look never reruns a point; it redraws pages. Each layer here was drawn as written.

**On this page:** [The layers](#the-layers) · [The whole house](#the-whole-house) · [One errand: a style file](#one-errand-a-style-file) · [One Run alone](#one-run-alone) · [Statistics' look](#statistics-look) · [Recipes](#recipes) · [Checking before drawing](#checking-before-drawing)

## The layers

A page starts from `framework/schemas/style/base.toml` (rivet-mkhtml's look), and each layer over it names only what it changes, the last winning:

1. Himinbjorg's `style.toml`: every study on this machine;
2. the work dir's `style.toml`: every study here;
3. the errand file's `[plot] style_file`: a style file beside it;
4. `[plot]`'s own look keys in the errand file;
5. a set's, then a figure's, for their pages.

A style file holds look keys, in base.toml's tables (`[output]`, `[text]`, `[axes]`, `[curves]`, `[data]`, `[ratio]`, `[legend]`, `[heat]`). In `[plot]` the same keys sit one table down: a style file's `[curves] errors` is the errand file's `[plot.curves] errors`. Every look key, its default and values: [style settings](../../reference/settings/style.md). How the layers merge and are checked: [plots-style](../guide/plots-style.md).

## The whole house

```toml
# style.toml, at the work dir's root: every page of every study here
[legend]
position = "top-right"

[stats.duet]                      # a [stats] table: statistics' drawings, not plot's pages
side_ticks = 3
```

The same file in Himinbjorg (`~/Himinbjorg/style.toml`) is every work dir's on this machine, under the work dir's.

## One errand: a style file

```toml
# configs/Demo/talk.toml: a style file
[text]
title  = 12.0                     # points
legend = 10.0

[curves]
errors     = "band"               # bars, band or none
band_alpha = 0.25
```

Name it in the errand file, beside it:

```toml
# configs/Demo/mpi.toml
[plot]
style_file = "talk"               # configs/Demo/talk.toml
```

A Run's plot document keeps the `[plot]` it was first written with, so an existing Run takes the change only when told:

```bash
heimdall plot Demo/mpi/01_pt0 --with Demo/mpi --keep style --plan   # "would keep Demo/mpi/01_pt0: [plot].curves, [plot].text"
heimdall plot Demo/mpi/01_pt0 --with Demo/mpi --keep style          # write the config's look into the Run's document, and draw
```

A new Run takes it at once. A style file holding `[stats]` is refused: statistics' look comes from the two `style.toml` files alone.

## One Run alone

Every drawing reads the Run's own `results/<A>/<E>/<R>/plot.toml`. Its `[plot]` and `[stats]` are yours: edit them and draw again.

```bash
$EDITOR results/Demo/mpi/01_pt0/plot.toml      # [plot.curves] errors = "none", say
heimdall plot Demo/mpi/01_pt0
heimdall plot Demo/mpi/01_pt0 --with Demo/talk_pages    # or another errand file's look, this once
heimdall plot Demo/mpi/01_pt0 -o ~/talk/pages           # into another folder, the Run untouched
```

The folder with its `plot.toml` and `points/` can be copied anywhere and drawn there: it needs nothing else.

## Statistics' look

The summary, the views and the duets have their own look, `framework/stats/style.toml`: colours, page size, text sizes, colour maps and each view's own keys. It is laid over only by a `style.toml`'s `[stats]` tables, then by the errand file's `[stats] landscape_map` and `[stats.summary] density`. One view's sizes: `[stats.view.<view>]` in the errand file (`[stats.view.duet.text] cell = 5`). Every key: [stats look](../../reference/settings/stats-look.md).

## Recipes

| You want | Write (style file, or `[plot.…]` in the errand file) |
|---|---|
| bigger text for slides | `[text] title` (axis titles), `labels` (tick labels), `legend`, `page_title` |
| a page shape | `[output] size = [width, "auto"]` and `aspect` |
| a transparent background | `[output] background = "none"` |
| bands, not error bars | `[curves] errors = "band"` |
| curves coloured by value | `[plot.curves] colour_by = "pt0ref"` and `colormap` ([colormaps](../../reference/colormaps.md)) |
| a log axis | `[plot.axes.y] scale = "log"` |
| ROOT's old look | `[file] presets = ["heimdall:default", "heimdall:root"]` (the errand file's) |
| other formats | `[plot.output] formats = ["pdf", "png", "svg"]` |
| a curve's own label or colour | per quantity value: `style` on a `points` row ([plots-curves](../guide/plots-curves.md)) |

EPS draws a band or fill opaque, hiding what is under it: use pdf, png or svg for pages with bands.

## Checking before drawing

```bash
heimdall utils explain plot.curves.errors     # one key: type, default, values, effect
heimdall plot Demo/mpi/01_pt0 --plan          # each set's pages and curves; draws nothing
heimdall plot Demo/mpi/01_pt0 --working       # also <page>.working.pdf: what the engine did, marked
```

A key a layer cannot honour is refused, naming its table's keys: `the style has no key 'output.formats_note'`, with the hint `base.toml has: size, aspect, background, dpi, font, margins`.
