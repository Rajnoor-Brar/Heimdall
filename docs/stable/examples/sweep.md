---
id: example-sweep
summary: a whole parameter sweep against data, from an empty work dir to pages, numbers and a leaderboard: the file, the commands, what you get
code: framework/core/errand/config.py, framework/plots/plotdoc.py
---

# A parameter sweep against data

You vary one generator setting over four values, compare every value with a measurement on the same pages, and get a ranking of which value fits best. Everything here was run as written (at 2,000 events a point, with the card set to HERA's beams).

**On this page:** [The setup](#the-setup) · [The errand file](#the-errand-file) · [Running it](#running-it) · [What you get](#what-you-get) · [Variations](#variations) · [When it goes wrong](#when-it-goes-wrong)

## The setup

You need a work dir and a Pythia card. The card holds the physics; the errand file holds only what changes.

```bash
heimdall utils setup ~/studies/jets      # a work dir: configs/, modules/, heimdall.toml
cd ~/studies/jets
mkdir -p configs/Demo                    # an assignment: a folder of errand files and their cards
cp my_ep.cmnd configs/Demo/ep.cmnd       # e+p at 27.5 × 920 GeV, photoproduction on
```

The measurement is Rivet's own `ZEUS_2012_I1116258`, so no analysis needs building. An analysis of your own goes in `modules/<A>/Rivet/` and is built by `heimdall utils build` ([programs](../guide/programs.md)).

## The errand file

```toml
# configs/Demo/mpi.toml
[errand]
name          = "mpi"
assignment    = "Demo"
configuration = "pt0"                      # what `heimdall run Demo/mpi` runs
events        = 20_000
threads       = 4
chain         = [["pythia", "rivet"]]      # one group: Rivet reads Pythia's events through a FIFO

[cfgs.pt0]
description = "MPI's pT0Ref at four values"
points      = "pt0ref"                     # one point per value: one curve each

[cfgs.pt0_isr]
description = "pT0Ref against the ISR shower's alpha_s"
points      = { isr = "all", pt0ref = "all" }   # 2 × 4 = 8 points, isr slowest
plot_points = ["isr"]                      # a page folder per isr value; the pT0Ref values are its curves

[quantities.pt0ref]
to     = { pythia = "MultipartonInteractions:pT0Ref" }   # where the value goes: a key of Pythia's card
label  = '$p_{T0}^{\mathrm{ref}}$'
fixed  = "pt22"                            # its value in a configuration that does not vary it
points = [
  { tag = "pt19", value = 1.9, label = '$p_{T0}^{\mathrm{ref}}$ = 1.9 GeV' },
  { tag = "pt22", value = 2.2, label = '$p_{T0}^{\mathrm{ref}}$ = 2.2 GeV' },
  { tag = "pt25", value = 2.5, label = '$p_{T0}^{\mathrm{ref}}$ = 2.5 GeV' },
  { tag = "pt28", value = 2.8, label = '$p_{T0}^{\mathrm{ref}}$ = 2.8 GeV' },
]

[quantities.isr]
to     = { pythia = "SpaceShower:alphaSvalue" }
label  = '$\alpha_s^{\mathrm{ISR}}$'
fixed  = "as127"
points = [{ tag = "as120", value = 0.120 }, { tag = "as127", value = 0.127 }]

[tools.pythia]
card   = "ep.cmnd"                         # beside this file; each point's values are written over it
output = "events.hepmc"

[tools.rivet]
input    = "pythia"
analyses = ["ZEUS_2012_I1116258"]
output   = "jets.yoda"                     # the point's product, kept under results/

[plot.output]
formats = ["pdf", "png"]

[plot.ratio]
show = true                                # MC over data in a pad under each page

[plot.data]
legend = "ZEUS 2012"

[plot.data.map]                            # data only where you say: page → reference
"d01-x01-y01" = "rivet:ZEUS_2012_I1116258"
"d02-x01-y01" = "rivet:ZEUS_2012_I1116258"
```

What each part does:

- **`[quantities.<q>]`** is a thing you vary. `to` says where its value goes; a word the vocabulary knows (`energies`, `pdf`, `beams`, …) needs no `to`. A quantity that reaches no tool is refused: a value that changes only a folder name would be a silent lie. More forms (fields that move together, bundles, analysis options, seeds): [sweeps](../guide/sweeps.md).
- **`[cfgs.<name>]`** is one recipe of points. `points` is an expression: a name, a product `{ … }` or a sum `[ … ]`. `plot_points` picks which quantities make page folders; the rest make curves.
- **The chain** lists tools in groups. Tools in one group run together and pass data through FIFOs; a later group reads files ([chains](../guide/chains.md)).
- **`[plot.data.map]`** is explicit on purpose: two analyses' `d01` are different observables, so nothing is matched by name ([plots-data](../guide/plots-data.md)).

Every key, its type and default: [errand settings](../../reference/settings/errand.md), [plot settings](../../reference/settings/plot.md), or `heimdall utils explain <key>`.

## Running it

```bash
heimdall utils check Demo/mpi            # every configuration loaded, validated and planned: "ok … 12 point(s)"
heimdall run Demo/mpi --plan             # each point: its identity, seed, the card lines it changes, the argv
heimdall run Demo/mpi                    # runs pt0 (the file's configuration)
heimdall run Demo/mpi pt0_isr            # the other configuration
heimdall run Demo/mpi -D errand.events=2000   # a quick look: -D sets any key for this run only
```

On a terminal the app opens on the Run, and leaving it leaves the Run going. `heimdall runs` lists it, `heimdall runs -w` follows it again, `heimdall runs -s <Run>` stops it cleanly ([watching](../guide/watching.md)).

A second `heimdall run Demo/mpi` skips every complete point: a point's **identity** is a hash of everything that shapes its events (cards, binaries, seed, events), and a complete point with the same identity is never run again. Change a value and only that point reruns; change only `[plot]` and nothing reruns ([identity](../internals/identity.md)).

## What you get

```
results/Demo/mpi/01_pt0/                 a Run: one configuration's points
  plot.toml                              its plot document: what every drawing reads
  points/pt19/jets.yoda …                each point's product
  plots/totality/d01-x01-y01.pdf …       a page per histogram, every point a curve, data and ratio
  plots/index.html                       every page, to browse
  statistics/summary.html, summary.pdf   how well each point fits the data, and why
  statistics/explorer.html               the same numbers, to filter and sort
records/Demo/mpi/01_pt0/                 how it was made: configs, cards, provenance, seeds, logs
```

`01` is the Run's serial: a later run with changed inputs asks before it writes into a Run holding other points ([paths](../guide/paths.md)).

The leaderboard at the terminal:

```bash
heimdall u-res rank Demo/mpi/01_pt0      # each point's loss against the data, lowest first, and how it was made
```

How a point's loss is made (metrics, categories, weights, gates): [ranking](../guide/ranking.md). A report of pages and numbers as one PDF: [reports](../guide/reports.md).

## Variations

| You want | Change |
|---|---|
| a page per value instead of a curve | `plot_points = ["pt0ref"]` |
| only some values this once | `heimdall run Demo/mpi --points pt19,pt25` |
| a different fixed value for one configuration | `[cfgs.pt0_isr] fixed = { pt0ref = "pt25" }` |
| a Rivet analysis option as a quantity | `to = { "rivet/ZEUS_2012_I1116258" = "<OPTION>" }` (declared in its `.info`) |
| several configurations in one command, one Run after another | `[errand] sweep_runs = ["pt0", "pt0_isr"]` |
| more events, faster | [scale](scale.md) |
| on a cluster | [slurm](slurm.md) |
| the same pages with another look | [looks](looks.md) |

## When it goes wrong

- **`All analyses were incompatible with the first event's beams`**: the card's beams or energies are not the analysis's. Rivet checks both; ZEUS wants e⁺p at 27.5 × 920 GeV.
- **`unknown key 'formats'` … `belongs in [plot.output]`**: a look or output key in the wrong table. The hint names the right one.
- **A point failed:** `heimdall log Demo/mpi/01_pt0/pt22` shows its tools' last lines; running `heimdall run Demo/mpi` again runs it, since a failed point is not complete. Every common refusal: [failures](../guide/failures.md).
