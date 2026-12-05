# 22 Shards: a point as several runs, merged

Stage 2 of [work](../../../docs/rules/work.md). Source: the developer's design, given in conversation on 2026-12-05:
- a tool category for shard handling, a shipped program or a custom tool;
- a tool declares its shard handler, the arguments it gives the handler and the flags each mode adds;
- `combine` defines sharding and merging;
- `append` or `stack`;
- records hold the shards' configs;
- the identity follows the combined quantities' values.

Status: **approved 2026-12-05.** Gate 1 answered the same day: every item as recommended (the developer: "alright finalise the design for this"). Item 12 stands as recommended: no `name_event` key, `suffix` says it.

## What it makes

`combine` makes a point out of several runs of its chain, called its **shards**, which the shards' handlers merge into the point's products. Today `combine` is a separate stage that writes `<cfg>/<group>/` beside the points. Under this plan the merged result is the point itself, drawn and measured like any other.

Two modes, chosen per combined quantity:

| Mode | Shards are | Each shard runs | The handler (Rivet) | The point counts as |
|---|---|---|---|---|
| `append` | independent runs of one process (seeds) | `events / N` (the first `events mod N` shards one more) | `rivet-merge -e`: statistics add, σ averaged | `events`, in total |
| `stack` | sub-processes of one process (direct, resolved) | `events` each | `rivet-merge`: cross-sections add | `events` per sub-process |

```toml
[cfgs.default]
points  = { pdf = "all", process = "all", replica = "all" }
combine = { replica = "append", process = "stack" }   # each process's replicas appended, then the processes stacked
```

`combine = ["replica"]` is read as `{ replica = "append" }`, which is what it means today.

## Context, read from the code at `725ae60`

- **`combine` today** (V35, `post.py:18-20`, `149-209`) plans one more stage per group of points that differ only in the combined quantities. The stage is a `merge` tool (`framework/tools/merge/tool.toml`) over the group's YODA product, run once every point of the group is complete, into `<cfg>/<group>/`. The points stay points of their own.
  - `[outputs] combines = ["yoda"]` names the folder that merges (`tools_cards.combiner()`), so YODA is the only product it merges.
  - `{equivalent}` is an `[options]` flag (`-e`, default true): the mechanism the developer asks for (a tool configuration adding or leaving out a flag) exists already, as a tool folder's `[options]`.
- **`shards = K` today** (V31, `tools.py:137-215`) is another thing: K copies of one consumer within a point, fed one producer's events by dealing.
  - Only Pythia deals (`pythia/tool.toml:47`, `App_Pythia.cc:9-26`, including σ stamped on each output's last event, L2/L28), and only Rivet has `[shard] merge` (`rivet/tool.toml:34-37`).
  - The point's identity is unchanged, because the events are the same.
- **A replica** is a quantity with `to = { "<tool>/seed" = true }`: its value goes into the generator's `identity_parts["replica"]` (`tools_argv.py:78-79`), and so into the seed basis (`identity.py:73-87`) and the library key (`library.py:35-47`, the identity's parts). Seeds are disjoint across a plan (`record.assign_seeds`, `record.py:157-200`).
- **Seeds of library points** stay as made (live-seeds-library).

## The design

**Words.** A **shard** is one run of the point's chain, with its own values of the combined quantities, its own seed and its own records. Today's dealt consumer copies are renamed **copies** (`copies = K` on a consumer table), so the two never share a word. The **handler** is the program that merges a tool's shard products into the point's.

**Tool folders.** A new category `merger` holds handlers: a shipped program (`merge`, i.e. `rivet-merge`) or a user's own (an `exec` folder). A producing tool's folder names its handler, and what each mode sets in it:

```toml
# rivet/tool.toml
[shard]
handler = "merge"                          # a merger folder
append  = { equivalent = true }            # the handler's [options] each mode sets: -e
stack   = { equivalent = false }           # no -e
```

- A handler's argv takes `{shards}`, its listed value: the shards' outputs of that product, space-separated in shard order. It also takes `{partial:output}` and its `[options]`.
- A mode a tool's `[shard]` leaves out is refused for it. For example, Delphes trees could `append` by `hadd` but not `stack`.
- A tool whose outputs all stay inside the shard (a generator's FIFO, a `keep = false` file) needs no handler, so Pythia and Sherpa have none.
- A tool that writes a product inside a shard and has no handler is refused, naming it.

**Which tools run per shard, which once.** The groups up to and including each tool that has a handler run per shard. A group whose inputs are merged products runs once, after the merge: in `[["sherpa", "rivet"], "yd2rt"]`, `yd2rt` converts the merged `zeus.yoda`. The plan prints the tree: shards, each merge with its mode, then what runs once.

**Order.** Every `append` quantity merges before any `stack` quantity: replicas within each process, then the processes. Two quantities of one mode merge as one level (the outer product of their values).

**Identity:**
- A shard's identity is exactly what a point with those values has today. A shard is therefore a library entry, the same entry as today's replica point of that setup and event count.
- The point's identity is its shards' identities in order, each handler's identity (binary and argv, mode flags included) and the merge tree.

So:
- adding values (`s5`, `s6`) runs only the new shards;
- a changed handler merges again without generating anything;
- nothing a shard hashes changes.

**Seeds** come from each shard's identity, as replicas' do now, and stay disjoint. `"manual"`: the combined quantity's values are the seeds.

**Events.** `append` divides `events` among its shards, so a shard's `events` is its share, in its identity. `stack` gives each shard `events`. The record lists each shard's count and σ.

**Records and results:**
- `records/…/points/<point>/` holds the point's merge record: the shards in order, their identities and counts, each handler's command and the merged σ;
- `shards/<tag>/` holds each shard, linked to its library entry as a pooled point is today.
- `results/…/points/<point>/` holds the merged products, and `shards/<tag>/` each shard's.

The point's name is the name without the combined quantities' tags, as a combined group is named today.

**Running:**
- A shard is the unit that runs: `parallelism`, a cluster task and a worker each take shards.
- Each shard has its own lock, `.complete` and attempts.
- A point's merges run once its shards are complete; a failed shard reruns alone.
- The concurrency audit's K1 fix (completeness re-read after the lock) applies per shard.

**Views:**
- `--plan` shows the tree and each shard's events and seed.
- `status` counts shards within points.
- Plots and stats draw the point. Under `stack` they say "N events per component".
- A shard's curve stays drawable (`<point>/<shard>`), to see one seed's scatter.

## Gate 1 (2026-12-05): answered, every item as recommended

1. **The point's identity is built from its shards' identities, and each shard is a library entry.**
   - This changes what an identity hashes for a combined point, an ask-first change under the invariants.
   - `tests/golden/identity_parts.json` changes for the combine fixtures, with your word.
   - Shards' identities do not change.

   *Recommended: yes.*
2. **`combine = { <quantity> = "append" | "stack" }`,** the list form read as `append`. *Recommended: yes.*
3. **Today's `shards = K` becomes `copies = K`.** `shards` would stay readable, said as retired, until 2027-01-01, the date every alias has. *Recommended: yes.*
4. **The combine stage gives way to merged points.**
   - Old Runs' `<cfg>/<group>/` folders stay readable as they are.
   - A rerun makes merged points, its replica points coming from the library.

   *Recommended: yes.*
5. **The handler category is called `merger`.** Rivet: `append` sets `equivalent = true`, `stack` sets `equivalent = false`. *Recommended: yes.*
6. **A shard is the unit of scheduling** (parallelism, cluster tasks, workers), not a point. *Recommended: yes.*
7. **Delphes's handler (`hadd`, `append` only) is in this plan.** It is the case where copies or shards pay most. *Recommended: yes, as the last phase.*
8. **The generic dealer** (copies fed by a producer other than Pythia) is not in this plan: it is an issue, built when a measured chain needs it. *Recommended: as said.*

9. **A plain split: `shards = N` and `shard_events = S` on a configuration,** an implicit `append` over a shard index.
   - With `events`, the shard size wins: ⌈events ÷ S⌉ shards, the last one taking the remainder.
   - With `events` and `shards` alone, events ÷ N each, the first `events mod N` shards one more.
   - Without `events`, `events = N × S`.
   - All three disagreeing: S wins, and `--plan` says `shards` was set aside.

   *The developer's rule (2026-12-05).*
10. **Shard 1 carries no index:** its identity is an unsharded point of S events. A swept `events` then shares shards: at S = 10k, the 1M point is the 100k point's 10 shards and 90 more. *Recommended: yes.*
11. **`combine = { events = "append" }`:** each shard takes its value, not `events / N`, and the point counts the sum. *Recommended: yes.*
12. **No `name_event` key.** The count in a Run's folder name is `suffix` already:
    - unset: `["events"]` when `events` is a list;
    - `suffix = ["events"]`: always;
    - `suffix = []`: never.

    The errand-file docs say the three forms. *Recommended: as said; the developer asked for `name_event = true | false | "auto"`.*

Assumptions until corrected:
- merging is by product (YODA, ROOT trees); a quantity the shards do not share is the only thing combined;
- `stack`'s sub-processes are set by quantities (cards, processes), never by a seed;
- every analysis merged is re-entrant, which the merge already needs today.

## Phases, each a round, in this order

| Phase | Builds | Verified when |
|---|---|---|
| [P0 · audit](P0_audit.md) | `combine`, `_shard`, `post.py`, the library, identity, plots and stats of combined groups, read for every place a group or `shards` is meant | an audit file names each touch point with `file:line` |
| [P1 · copies](P1_copies.md) | `shards` → `copies` on consumer tables, the old name read until 2027-01-01 | the fast suite; a config with `shards` says it is retired |
| [P2 · mergers](P2_mergers.md) | the `merger` category; `[shard] handler`, `append`, `stack` in tool folders; `{shards}`; Rivet's and `merge`'s folders | tests: a handler's argv in each mode; a refused mode; a product without a handler refused |
| [P3 · planning](P3_planning.md) | a point expanded into shards and merges; the tree; events divided; seeds; shard identities equal today's replica points'; the point's identity | tests: a replica fixture's shards keep their identities; adding a value plans only it; `--plan`'s tree |
| [P4 · running](P4_running.md) | shards scheduled, merged once complete, per-shard resume; records and results layout; the K1 check per shard | tests: a failed shard reruns alone; a stop resumes; merged counts are Σ shards |
| [P5 · views and migration](P5_views.md) | plots, stats and status read merged points; `<point>/<shard>` curves; old combined folders still drawn; docs | the seed-sweep fixture drawn from merged points; an old Run's group still drawn |
| [P6 · Delphes](P6_delphes.md) | `hadd`, `append` only | a Delphes fixture with 2 shards merged |

## Always / Never

- **Always:**
  - the order of the concurrency round first where both touch `run_points` (K1, K3, `core_weight`), or K1 built in P4;
  - a shard is exactly a point of today, with its identity, seed, records and library entry;
  - a merge says its mode.
- **Never:**
  - change what a shard hashes;
  - merge `stack` and `append` in one level;
  - merge a product with a handler that does not declare the mode;
  - regenerate `tests/golden/identity_parts.json` to pass.

## Decision log

- 2026-12-05: the developer's design taken as the source; `split` renamed `append`; the mode set per combined quantity (both kinds in one point). Gate 1 asked.
- 2026-12-05: a plain split by `shards` and `shard_events` (the developer's precedence rule), events combined, and `name_event` brought to the gate (items 9–12).
- 2026-12-05: gate 1 answered, every item as recommended; plan approved; phase files written. Two choices made in writing them, open to correction: an index shard's folder tag is `shard<k>`; a mode's table may carry `args` (extra arguments, appended) beside the handler's options.
- 2026-12-05: written as round 46 with design 19; on Slurm a point's merge runs in the worker that ends its last shard, the finish job merging what is left.

## Progress

- [x] Plan written (2026-12-05).
- [x] Gate 1 answered; plan approved (2026-12-05).
- [x] Phase files written.
- [x] Phases written as [round 46](../../implementation/46_sites_shards/00_Plan.md), combined with design 19's P2–P5 (2026-12-05).
- [ ] P0 audit.
