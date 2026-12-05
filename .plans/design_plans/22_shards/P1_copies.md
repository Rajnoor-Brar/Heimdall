# P1 · `shards` becomes `copies`

Today's `shards = K` on a consumer table (V31: K copies of one consumer fed by dealing; the point's identity unchanged) is renamed **`copies`**, so "shard" is left for P3's.

## The work

- The schema gets `[tool.copies]`. `[tool.shards]` is read as `copies` until 2027-01-01 and said once as retired, as every alias with that date.
- `tools.py`'s `_shard` and its names become `_copies`. The working folder `logs/<point>/shards/` becomes `copies/`. `tools_point`'s `shard` flag becomes `copy`.
- `rivet/tool.toml`'s `[shard] merge = "merge"` moves to `[copies] merge = "merge"`, so P2's `[shard]` has one meaning.
- Docs: decision V31's text, the guides that say `shards = K` (scale, chains, the seed-sweep fixture's comments), and the generated reference.

## Unchanged

What `copies` does, its identity and its products. A point with `copies = 10` has the identity it had with `shards = 10`.

## Checks

- `test_shards.py` becomes `test_copies.py`, with `copies`.
- A config with `shards = 4` plans as before and says `shards` is retired.
- The identity golden file is unchanged.
- The fast suite.

Blocked by: P0.
