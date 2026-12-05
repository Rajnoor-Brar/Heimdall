# P3 · Planning: a point expanded into shards and merges

## Forms in a configuration

| Form | Means |
|---|---|
| `combine = ["replica"]` | `{ replica = "append" }` |
| `combine = { replica = "append", process = "stack" }` | each process's replicas appended, then the processes stacked |
| `shards = N`, `shard_events = S` | an `append` over an implicit shard index (gate item 9) |
| `combine = { events = "append" }` | shards of the listed counts, the point counts their sum (item 11) |

**Sizing a plain split** (item 9):
- `events` + `shard_events` (± `shards`): S each, ⌈events ÷ S⌉ shards, the last taking the remainder.
- `events` + `shards`: events ÷ N, the first `events mod N` shards one more.
- `shards` + `shard_events`, no `events`: `events = N × S`.
- All three disagreeing: S wins, and `--plan` says `shards` was set aside.

## The plan of a point

- **The shards.** One per combination of the combined quantities' values (and the shard index). Each is planned exactly as a point is today (`tools.plan_point`), with its values and its `events` (its share under `append`, the whole under `stack`, its value for a combined `events`).
  - Its identity is that point's: a shard of a replica fixture has the identity the replica point has now.
  - The shard index enters as a replica does (`identity_parts["replica"]`), except for shard 1, which carries none (item 10).
  - Folder tags: a combined quantity's own tag; `shard<k>` for the index.
- **The groups.** The groups up to each tool with a handler run per shard. A group whose inputs are merged products runs once, after the merges. Everything else, such as a product written in a shard without a handler or a mode undeclared, is refused (P2's refusals).
- **The merge tree:**
  - every `append` level before any `stack` level;
  - two quantities of one mode merge as one level (their outer product);
  - each level, for each product with a handler, runs one merge with that mode's options.
- **The point's identity** (gate item 1):
  - its shards' identities in shard order;
  - each merge's handler identity (its folder's identity parts, argv with the mode's options);
  - the tree;
  - the tools that run once.

  It replaces today's combined group's identity, and `tests/golden/identity_parts.json` changes for the combine fixtures, with the developer's word given at gate 1.
- **Seeds.** Each shard's from its own identity (`record.assign_seeds`, unchanged), disjoint across the whole plan. `"manual"`: a combined seed quantity's values are the seeds.
- **The library.** Each shard is keyed as a point (`library.key`). A shard already in the library is a hit, as a replica point is today. The merged point is a Run's own: its products are derived, and remade from the shards when missing.

## `--plan` and `--why`

- `--plan` prints each point's tree: its shards (tag, events, seed, `library <key16>` or `to run`), each merge (level, mode, handler argv), then what runs once.
- `--why` names a changed shard, or a changed handler (which merges again and generates nothing).

## Checks

- Tests on the seed-sweep fixture: each shard's identity equals the replica point's identity at the parent commit.
- Adding `s5` plans only `s5` and the merges.
- `shards = 4` + `shard_events = 250k` plans 4 shards of 250k and `events = 1M`; `events = 1M` + `shards = 3` plans 333,334 / 333,333 / 333,333.
- `events` swept `[100k, 1M]` with `shard_events = 100k` plans the 1M point's first 10 shards as the 100k point's.
- Shard 1 of a split equals an unsharded point of S events.
- `combine = { replica = "append", process = "stack" }` plans appends below stacks.
- An undeclared mode is refused.
- `--plan`'s tree text.

Blocked by: P2.
