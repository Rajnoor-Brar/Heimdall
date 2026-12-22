---
id: scale
summary: making a study bigger: copies of a tool, several points at once and their cores, shards and combine, the points library, seeds, several event counts
code: framework/core/execution/point.py, framework/core/execution/sizing.py, framework/core/tools/record.py, framework/core/tools/tools.py, framework/core/tools/tools_point.py, framework/core/errand/config.py, framework/core/cli/stage.py, framework/core/tools/planning.py
---

# Scale and statistics

How to run a study on a cluster: [slurm](slurm.md); from this machine on another: [sites](sites.md).

**On this page:** [More Rivets](#more-rivets) · [Several points at once](#several-points-at-once) · [Shards and combine](#shards-and-combine) · [The same point twice](#the-same-point-twice) · [Several event counts](#several-event-counts) · [Seeds](#seeds)

## More Rivets

A Rivet process uses one core, so in a Pythia → Rivet chain it is the limit (about 1,500 events/s with ZEUS_2012), and more Pythia threads only wait for it.

```toml
[tools.rivet]
input    = "pythia"
analyses = ["ZEUS_2012_I1116258"]
output   = "validation.yoda"
copies   = 10                    # 10 Rivet processes, each on a share, merged into validation.yoda
```

Nothing else changes. The events and result are the same as with one copy; the point reruns, since its commands changed. Every analysis must be re-entrant (`Reentrant: true` in its `.info`). The copies are merged by the tool folder's `[copies] merge` (Rivet's: `merge`, `rivet-merge -e`), and the merged count is checked against the events dealt. The old name, `shards = K` on a tool table, is refused, naming `copies`. The copies' files are still written under the point's `shards/`.

## Several points at once

```toml
[errand]
threads = 5                      # each point's Pythia threads

[local]
workers = 4                      # 4 points at a time; "auto", the default: as many as fit
cores   = "0-19"                 # the CPUs this Run may use; 0, the default: every one
```

Every point gets exactly its one-at-a-time result, and `[local]` reruns nothing. (`parallelism`, its old name, is refused.) It stands in the errand file, a configuration's (`[cfgs.<name>.local]`), the work dir's `heimdall.toml` or `machine.toml`, the nearest winning; on Slurm a job's size says how many run ([slurm](slurm.md)). Each point keeps its own folder. `--plan` prints the estimate, a `cores:` line naming each table's terms when several points run, and warns past the machine.

**The cores a point needs** are its busiest group's: per table, ⌈P × instances × per-instance cores × `core_weight`⌉ at P points at once, summed. `core_weight` (a tool folder's `[tool] core_weight`, a table's over it) is the share of its cores a tool keeps busy: Rivet 0.5, `yd2rt`, `merge` and `hadd` 0.25, every other 1. So Pythia (1 thread) and Rivet at P = 2 need 2 + 1 = 3 cores. `"auto"` is the largest P whose need fits `cores` (a `taskset` narrows them); `threads = 0` is still every core of the machine, as it is in each identity. A tool's `cores = 0` counts none. `core_weight` is in no identity.

## Shards and combine

A configuration's `combine` merges a quantity's values into one point, each value a **shard**:

```toml
[cfgs.default]
points  = { pdf = "all", replica = "all" }   # 4 PDFs × 5 seeds
combine = { replica = "append" }             # one point per PDF: 5× the statistics

[quantities.replica]
to     = { "pythia/seed" = true }            # only changes the seed
points = [{ tag = "s1", value = 1 }, { tag = "s2", value = 2 }, { tag = "s3", value = 3 }]
```

- **`append`** divides a point's events among its shards, as replicas of one sample (Rivet: statistics added, σ averaged); **`stack`** gives each its own, as sub-processes (cross sections added). A list, `combine = ["replica"]`, is `append`. A tool's `[shard]` says which modes it allows and which merger merges them; a stacking combine of a tool that allows only `append` (Delphes, merged by `hadd`) is refused, naming it.
- **A plain split:** `shards = N` or `shard_events = S` on `[errand]` or a configuration splits each point into shards `shard1` … `shardN`, the first shards an event more. Shard 1 of a split is the point unsharded.
- **A merged point** is named by its other quantities' tags (`combined` when none are left). Each shard is a point of its own, `<point>/shards/<tag>`, with its records, seed, lock and library entry; the merged point's chain is its merges, `append` before `stack`, then what runs once on the merged products. Its identity holds its shards' identities and the tree. `--plan` prints the tree under it: each shard's tag, events, seed and library key, each merge's level, mode and argv.
- **Run as points:** shards run as points do, each on one worker, and their merge is a task of its own. `merge.json` beside its provenance records each shard's and merge's count and σ; an `append` whose count is not its inputs' sum fails the point and keeps its shards.
- **Spares:** `spares = K` beside a plain split adds K shards of its size (`shard<N+1>` …, seeded as shards are); `events` stays what the merged point holds (`shard_events = 500_000`, `spares = 5` at 10M events: 25 may run, the first 20 complete are merged). A spare waits until nothing else is ready (`[runs] spares = "last"`), or runs only in a failed shard's place (`"on_failure"`); under either it steps in for a shard that fails. Once the point has its shards, the spares left are not run or are stopped, never a failure; the point fails only when fewer than N can complete. Refused: spares without a plain split, or with shards of two sizes (naming the `events` that divide evenly). `merge.json` records which were merged. **For physics:** the shards left out are the slowest, not a random sample where a generator's speed depends on what it draws: compare once with `spares = 0`.
- **Drawn as a point:** the merged point is a curve; a set names one shard as `<point>/<shard>`. `heimdall status` and `heimdall runs` count shards beside points.

A second configuration with the same points and no `combine` gets the same seeds and draws each as its own curve: how far one seed wanders. To merge at drawing only, use a set's `merge` with `how = "combine"` ([sets](plots-sets.md)).

Or merge once after every point, at the chain's end:

```toml
[cfgs.replicas]
points = "replica"
chain  = [["pythia", "rivet"], { after = ["merge"] }]

[tools.merge]                        # rivet-merge -e
input  = "jets.yoda"                 # that product of every point
output = "merged.yoda"
```

`{ before = [...] }` first in a chain runs once before every point, `{ after = [...] }` last once after them (the `pre` and `post` stages); `[errand] before` and `after` give every configuration one. An `after` group runs only when every point is complete, and reruns when any changes. The old keys `pre` and `post` are refused, naming `before` and `after`.

## The same point twice

Two Errands, or two Runs, that ask for the same physics (the point's name apart) run it once: the library is the default (`[errand] library`, or per configuration, inherited). The first makes the point into the points library, the others link it and say how many came from it and which Run made them. `--plan` and `--why` show a hit.

`"fill_only"` makes the entries and nothing else, for a Run that only feeds the library; `"existing_only"` makes a Run of the points the library already holds and generates nothing, planning the rest as absent; `false` keeps a Run's points its own. A point already in its Run's own folder stays there until `heimdall u-lib adopt` pools it. [The library](outputs.md#the-points-library).

## Several event counts

`events = [100_000, 1_000_000]` in a configuration is one configuration per count, `<name>_<count>`, run in turn.

## Seeds

By default a point's seeds follow its generator's identity, so one setup always gives the same events. A `Random:seed` in your card is not used, as the runner sets it; the plan says so. To choose:

```toml
[errand]
seed = 3245364                   # "identity" (the default), "random", or an integer; a configuration may say its own

[quantities.seed]                # or one exact seed per point
to     = { "pythia/seed" = true }
points = [{ tag = "1001", value = 1001 }, { tag = "2001", value = 2001 }]
```

- **An integer:** at `threads = 12` the point uses seed … seed + 11. Space varied seeds by at least `threads`: two points of one setup whose blocks overlap would repeat events, so the plan refuses them.
- **`"random"`:** drawn each time a point runs. A complete point keeps its sample; `--rerun` draws again.
- **From the library:** a point the library gives keeps the seed it was made with, so `"random"` draws once per setup; fresh events take `--rerun` or `library = false`. Seed replicas are entries of their own: two Runs' replica `s1` of one setup are the same events, so merge replicas within a Run, not across Runs.
- **Repeating a point:** `provenance.json` records its seed. `heimdall u-rec reproduce records/…/<point>/provenance.json` runs it again beside the original and compares the products; `--anyway` runs today's setup with the recorded seed.
