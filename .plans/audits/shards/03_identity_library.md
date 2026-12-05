# Identity, seeds and the library

| # | Touch point | Assumes | Changed by | A test that fails today once built |
|---|---|---|---|---|
| I1 | `identity.py:23-38` (`identity_parts`) | a point's parts are its own steps', groups, prelim, seeds; a stage adds `upstream` | P3.3: a point with shards hashes its shards' identities in order, each merge's handler parts and argv, the tree and the tools that run once; a shard's parts are a point's of today | `test_shards_plan`: a seed-sweep shard's identity equals the replica point's at `f339de9` |
| I2 | `identity.py:73-87` (`seed_basis`), `tools_argv.py:78-79` (`identity_parts["replica"]`) | a replica's value enters the generator's parts | unchanged for a shard; the implicit shard index enters as a replica does, shard 1 none (gate item 10) | `test_shards_plan`: shard 1 of a split equals an unsharded point of S events |
| I3 | `record.py:157-200` (`assign_seeds`) | seeds disjoint across the plan's points | P3.2: assigned across every shard of the plan; a merged point has no seed of its own | `test_shards_plan -k seeds` |
| I4 | `library.py:35-47` (`parts`, `key`), `:63-77` (`link`) | a point is a library entry; its Run folders are relative links into `library/` | P3.2, P4.3: each shard is keyed and linked as a point is; the merged point is the Run's own | `test_shards_run -k library` |
| I5 | `record.py:344-358` (`is_complete`, `stale`), `PointLock` | one marker and lock a point | P4.1: a shard has its own; the merged point's marker holds its own identity | `test_shards_run -k unit` |
| I6 | `tests/golden/identity_parts.json`: 20 `Demo/seed_sweep|default|<pdf>_s<k>` entries | each replica is a point | P3.3: those 20 become 4 merged points whose parts list 5 shards; every other entry unchanged | `test_identity_golden` after the regeneration, its diff read line by line |
