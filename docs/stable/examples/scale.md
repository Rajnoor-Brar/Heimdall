---
id: example-scale
summary: a sweep at ten million events a point: Rivet copies, points at once, a point cut into shards with a spare, seeds merged as replicas; what each costs and changes
code: framework/core/errand/config.py, framework/core/errand/sweep.py
---

# Ten million events a point

The [sweep](sweep.md) again, now big enough to matter: each point gets 10M events, cut into shards that run at once and merge when the last one ends. Every block here was planned with `--plan` and its output read.

**On this page:** [The four levers](#the-four-levers) · [The errand file](#the-errand-file) · [Looking before running](#looking-before-running) · [Running and following](#running-and-following) · [Choosing the numbers](#choosing-the-numbers)

## The four levers

| Lever | Where | What it does | Changes the events? |
|---|---|---|---|
| `copies = K` | a tool table | K processes of one tool share a point's events (Rivet is single-threaded, so it is the usual bottleneck) | no; the point reruns once, since its commands changed |
| `workers` | `[local]`; on Slurm, `[slurm] sizes` | several points (or shards) at once | no; nothing reruns |
| `shards`, `shard_events`, `spares` | `[errand]` or a configuration | each point cut into shards, each its own seed and its own job, merged at the end | yes: other seeds |
| `combine = { q = "append" }` | a configuration | a quantity's values (seeds, say) merged into one point | yes |

What each guarantees and refuses: [scale](../guide/scale.md).

## The errand file

```toml
# configs/Demo/big.toml
[errand]
name          = "big"
assignment    = "Demo"
configuration = "pt0"
events        = 10_000_000
threads       = 4                          # each Pythia's threads
chain         = [["pythia", "rivet"]]

[local]
workers = "auto"                           # as many points or shards at once as [local] cores allows

[cfgs.pt0]
description  = "Four pT0Ref values, 10M events each, cut into 2M-event shards"
points       = "pt0ref"
shard_events = 2_000_000                   # each point: 5 shards, each its own seed, merged when the last ends
spares       = 1                           # one more shard; the first 5 to finish are merged

[cfgs.seeds]
description = "One value as five seeds, 400k events each, merged into one 2M-event point"
points      = { pt0ref = "pt22", replica = "all" }
combine     = { replica = "append" }       # one point: its events dealt among the five seeds
events      = 2_000_000

[quantities.pt0ref]
to     = { pythia = "MultipartonInteractions:pT0Ref" }
fixed  = "pt22"
points = [{ tag = "pt19", value = 1.9 }, { tag = "pt22", value = 2.2 },
          { tag = "pt25", value = 2.5 }, { tag = "pt28", value = 2.8 }]

[quantities.replica]
to     = { "pythia/seed" = true }          # changes only the seed
points = [{ tag = "s1", value = 1 }, { tag = "s2", value = 2 }, { tag = "s3", value = 3 },
          { tag = "s4", value = 4 }, { tag = "s5", value = 5 }]

[tools.pythia]
card   = "ep.cmnd"
output = "events.hepmc"

[tools.rivet]
input    = "pythia"
analyses = ["ZEUS_2012_I1116258"]
output   = "jets.yoda"
copies   = 3                               # three Rivets share each Pythia's events, merged into jets.yoda
```

- **`shard_events`** and `shards = N` are two ways to say one split. Shard 1 of a split is the point as it would be unsharded.
- **`spares`** run extra shards and merge the first ones done. The dropped shards are the slowest, which is not a random sample when a generator's speed depends on what it draws: compare once with `spares = 0`.
- **`append`** deals a point's events among its shards, as replicas of one sample; **`stack`** gives each shard its own events, as sub-processes whose cross sections add. Which modes a tool allows is its folder's `[shard]` ([tool-contract](../internals/tool-contract.md)).
- **`copies`** needs every analysis re-entrant (`Reentrant: true` in its `.info`). Heimdall does not check it: read the `.info` before you set it.

## Looking before running

```bash
heimdall run Demo/big --plan
```

prints each point with its shards, one line each with its events, seed and library key, then each merge's argv:

```
point 1 pt19   identity cb40bb5c1229   10,000,000 events, 6 shards (append shard), 5 of them merged: the first 5 complete of 6 (1 spare, waiting)
  shard shard1            2,000,000 events   seed 31970962   (library 46cf99e0c2444486, to run)
  …
  shard shard6            2,000,000 events   seed 229235978   (spare: library 4ef8412a5b99b7da, to run)
  merge 1 append (6): …/rivet-merge -e -o …/points/pt19/jets.partial.yoda …/shards/shard1/jets.yoda …
```

`heimdall run Demo/big seeds --plan` shows the other recipe: one point, five shards of 400,000 events, one per seed.

## Running and following

```bash
heimdall run Demo/big                    # here, on [local] cores (taskset narrows them)
heimdall status Demo/big                 # each point: complete, running, failed; shards counted ("6 shards, 1 spare")
heimdall runs -w                         # the app: each foreman, point, shard and tool
heimdall run Demo/big --with slurm       # the same points as Slurm jobs: [slurm](slurm.md)
```

- **Stopping is safe.** `heimdall runs -s` stops a run cleanly; the next `heimdall run Demo/big` skips each complete shard and runs the rest.
- **Each shard is a task of its own**, `<point>/shards/<tag>`, with its records, seed and library entry. The merge is a task too, ready when enough shards are complete; `merge.json` beside its provenance holds each shard's count and cross section.
- **On the pages** the merged point is one curve. A set can draw a single shard as `<point>/<shard>` ([plots-sets](../guide/plots-sets.md)).
- **How far one seed wanders:** a second configuration with the same points and no `combine` gets the same seeds and draws each as its own curve.

## Choosing the numbers

- **Cores.** A point needs its busiest group's cores: per tool, instances × cores × `core_weight` (Rivet counts half a core, mergers a quarter). Pythia with 4 threads and 3 Rivets is 4 + 1.5, rounded up. `--plan` warns when a choice goes past the machine; `[local] workers = "auto"` picks the largest that fits.
- **Copies before shards.** If Pythia is waiting for Rivet, more copies speed every point up without changing its events. Shards change the seeds, so their points are other events.
- **Shard size.** Aim for shards that each finish well inside a Slurm job's time limit, so a stopped or lost job loses one shard, not a point.
- **Storage.** `--plan`'s first line says the records' size. Each shard keeps its own records; `[run] keep` and `--keep` keep more ([files](../../reference/files.md)).
