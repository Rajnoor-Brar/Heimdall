---
id: example-plot-any-files
summary: pages from YODA or ROOT files Heimdall did not make: one command with overlay, or a hand-written plot.toml in any folder, with labels, data, a ratio, sets and statistics
code: framework/plots/plotdoc.py, framework/utilities/overlay/overlay.py
---

# Pages from any YODA files

You have YODA files from anywhere (a colleague, an old study, another framework) and want Heimdall's pages of them. Two ways; both were run as written.

**On this page:** [Which way](#which-way) · [One command: overlay](#one-command-overlay) · [A folder with a plot.toml](#a-folder-with-a-plottoml) · [What the folder may hold](#what-the-folder-may-hold) · [When it goes wrong](#when-it-goes-wrong)

## Which way

| You want | Use |
|---|---|
| a quick look, every object of a few files on one page each | `heimdall u-res overlay` |
| pages you restyle and draw again, sets, data maps, statistics and a ranking | a `plot.toml` beside the files, drawn by `heimdall plot` |

Both need no errand file and no run. `heimdall plot` needs a work dir around the folder (`heimdall utils setup <dir>` makes one), for its caches and `datasets/`.

## One command: overlay

```bash
heimdall u-res overlay a.yoda b.yoda --labels "Tune A,Tune B" --ratio --objects "/MC_JETS/*"
heimdall u-res overlay a.yoda b.yoda --ref ZEUS_2012_I1116258 --ratio    # Rivet's reference data as data
heimdall u-res overlay sweep.root                                         # a merged sweep: a curve per point
```

A page per object, a curve per file; `-o DIR` chooses where, `--style FILE` lays a style file over the base look. Every flag: [commands](../../reference/commands.md#heimdall-u-res-overlay); more: [overlay](../guide/overlay.md).

## A folder with a plot.toml

A **plot document** is what every Heimdall drawing reads: the run's own `results/<A>/<E>/<R>/plot.toml` is one. You can write one by hand for any folder: it says which files are which points, and how to draw them.

```
studies/jets/            a work dir
  datasets/photo_eic_data.yoda     reference data: a bare file name in [plot.data] is found here
  mine/
    plot.toml
    mini_27x920_ep_NNLO.yoda
    mini_27x920_ep_MSTW.yoda
```

```toml
# mine/plot.toml
[source]
format = 3                        # the document format this Heimdall reads
label  = "NNLO against MSTW"

[axes]
vary = ["pdf"]                    # the quantities that vary: each value a curve

[quantities.pdf]
points = [{ tag = "nnlo", value = "NNLO", label = "NNLO" },
          { tag = "mstw", value = "MSTW", label = "MSTW 2008" }]

[members.nnlo]                    # a point: its file and its value
yoda     = "mini_27x920_ep_NNLO.yoda"      # beside this file, or an absolute path
complete = true
values   = { pdf = "nnlo" }

[members.mstw]
yoda     = "mini_27x920_ep_MSTW.yoda"
complete = true
values   = { pdf = "mstw" }

[plot]
objects = ["/*/d0[1-3]-*"]        # only these objects

[plot.output]
formats = ["png"]

[plot.data]
file = "photo_eic_data.yoda"      # under the work dir's datasets/

[plot.data.map]                   # explicit: page → reference object
"d01-x01-y01" = "/REF/photo_eic/d01-x01-y01"

[plot.ratio]
show = true
```

```bash
cd studies/jets
heimdall plot ./mine              # a folder is written with ./ or a full path; a bare name is read as a Run's address
```

```
plot (mpl): 3 of 3 page(s) drawn in 1 page set(s)
```

The pages are in `mine/plots/totality/`, with `index.html`. Edit `[plot]` and draw again; `heimdall plot ./mine -o elsewhere/` draws into another folder and leaves `mine/` alone.

**Two quantities**, a page per energy and a curve per PDF: list both under `[axes] vary`, set `plot_points = ["energies"]` in `[axes]`, give each `[quantities.<q>]` its points and each member both values.

## What the folder may hold

| Table | Holds | Checked |
|---|---|---|
| `[source]` | `format` (required), `label`, `title`, … | an unknown key is refused, naming the known ones |
| `[axes]` | `vary`, `plot_points`, `fixed`, `combine` | required |
| `[quantities.<q>]` | `points`: rows of `tag`, `value`, `label`, `style` | a member's value must be one of its tags |
| `[members.<point>]` | `yoda` (or `yodas`, several), `complete`, `values` | required; at least one |
| `[plot]`, `[stats]`, `[ranking]` | what to draw and measure, and how it looks | as an errand file's: every key in [plot settings](../../reference/settings/plot.md) |

A member that is not `complete = true` is left off the pages (`--plan` says `1 of 2 point(s) complete`). Since the folder has no records, a member is complete as its entry says.

From here on it is an ordinary document:

- **Sets of pages:** `[plot.sets.<name>]` pick points, page axes and curve groups ([plots-sets](../guide/plots-sets.md)).
- **Statistics and a ranking** against the data: `heimdall u-res stats ./mine` measures them (`mine/statistics/summary.html`; `heimdall plot` alone draws pages), then `heimdall u-res rank "$PWD/mine"` prints the leaderboard; `rank` takes the folder's full path, not `./mine`. Statistics need enough points to compare: [ranking](../guide/ranking.md).
- **A look:** a work dir's `style.toml` and `[plot]`'s look keys ([looks](looks.md)).
- **ROOT files:** a member's `yoda` may be a `.root` file; its histograms and graphs are read as YODA objects ([plots-data](../guide/plots-data.md)).

## When it goes wrong

| Message | Means |
|---|---|
| `not inside a work dir` | `heimdall plot` needs one around the folder |
| `mine is not a Run: it takes <A>/<E>/<R>, <A>/<E> or <A>/<E>/across` | write the folder as `./mine` |
| `… has no [plot] table` | add `[plot]`, even with nothing under it but its subtables |
| `the plot document has no [axes]` | `[source]`, `[axes]` and `[members]` are required |
| `unknown key 'formats'` … `belongs in [plot.output] or [stats]` | a key in the wrong table: the hint names the right one |
| `[plot.data] names a file but no map` | data are drawn only through `[plot.data.map]` |
| `the reference data file does not exist` … `datasets/…` | a bare data file name is under the work dir's `datasets/`; or write a path |
