---
id: first-run
summary: a first run from a new work dir to drawn pages, what to look at, and how a Run behaves on a terminal
code: framework/core/offices/setup.py, framework/core/cli/commands.py, framework/core/cli/run.py
---

# A first run

With the stack built ([fresh-machine](../setup/fresh-machine.md)):

```bash
gjallarhorn                              # the environment
heimdall utils setup ~/Study --example jets    # a work dir with the demo assignment
cd ~/Study && heimdall utils build             # its Rivet analysis and module programs
heimdall utils check Demo/jets                 # every configuration planned; nothing run
heimdall run Demo/jets single --plan     # what would run
heimdall run Demo/jets single -D errand.events=50000
```

`--assignment A` instead of `--example` gives a starter of your own, and `--git` commits it. `heimdall utils recognise <dir>` records work dirs so `gjallarhorn <title>` finds them from anywhere.

`single` is one point: App_Pythia generates 27.5 × 920 GeV e⁺p photoproduction into a FIFO, Rivet's `photo_eic` reads it, the YODA is converted to ROOT, and 17 pages are drawn, those ZEUS measured against its data. On a terminal the app opens on the Run and shows each tool at work; `--wait` prints plain lines instead, and `--detach` returns at once.

| Look in `…/Demo/jets/03_single/` | For |
|---|---|
| `results/…/points/point/` | `jets.yoda`, `jets.root`: the products (a link into the points library) |
| `results/…/plots/totality/` | the pages, and `index.html` |
| `results/…/statistics/all/` | `statistics.csv`, each point's numbers against the data on each observable; the views; `summary.pdf`, the points ranked |
| `results/…/plot.toml` | its plot document; its `[plot]` is yours to edit |
| `records/…/points/point/` | `cards/`, `context.toml`, `commands.sh`, `provenance.json`, `identity.json`, `.complete` |
| `records/…/configs/` | the errand file and cards it ran with, and what each point was given |
| `records/…/logs/` | what the tools and Heimdall's staff said, read with `heimdall log Demo/jets/03_single/point` |

`Demo/jets/03_single` is the Run's address, and every command that takes or prints a folder names it so.

Run the same command again and nothing happens. Change a card, an event count or a binary and it runs again.

## A Run on a terminal

```bash
heimdall run Demo/jets energy_pdf        # 16 points: 4 beam energies × 4 PDFs
heimdall runs -w                         # from another terminal: the app, on the latest Run
heimdall plot Demo/jets energy_pdf       # redraw from what is on disk
```

A Run never depends on the terminal that started it: leaving the app, Ctrl-C or closing the terminal leaves it going. What you ask of it, you ask by name, from any terminal:

| Command | In the app | Does |
|---|---|---|
| `heimdall runs` | Runs | lists the Runs by address, `<A>/<E>/<R>`; a unique tail of one is enough below |
| `heimdall runs -s <Run>` | `s` | stop: running points end by themselves, none starts. `-ss` kills what is running |
| `heimdall runs -p <Run>`, `-r <Run>` | `p`, `r` | pause: no point starts, and the Run waits; resume |
| `heimdall run <Run>` | | goes on with one that was stopped: complete points are skipped |

More: [watching](../guide/watching.md). A Run still ends when what holds its processes ends: logging out where systemd ends a user's processes (`loginctl enable-linger` keeps them), an allocation's end on a cluster, an Apptainer shell started with `--pid` or `--containall`.
