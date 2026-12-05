# Cores: shards as the unit of scheduling

Round 45 built `execute.demand(plan, P)`, `CoreTerm`, `auto_parallelism` over `paths.usable_cores()`, and the K1 re-check under a point's lock.

| # | Touch point | Assumes | Changed by | A test that fails today once built |
|---|---|---|---|---|
| K1 | `execute.py` `run_points` (`stale` once, then `run_point` re-reads under the lock) | the unit is a point | P4.1: the unit is a shard, each with its lock and marker; the re-check per shard | `test_shards_run -k unit` |
| K2 | `execute.py` `cores_parts`, `demand`, `costliest`, `auto_parallelism` | a point's busiest group | P4.1: a shard's (a shard is a point of today); a merge is one more job of one core weighted by its folder (`merge` 0.25) | `test_parallel`: a sharded point's `demand` is its shard's |
| K3 | `stopping.Stopper.cap`, `cli_runs` `--jobs` | points at once | P4.1: shards at once | — |
| K4 | `cluster.cpus` | a task runs a point | P5: a worker's CPUs | `test_slurm_workers -k cpus` |
