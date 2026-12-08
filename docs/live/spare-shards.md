---
id: live-spare-shards
summary: spare shards (V592): `spares = K` beside a plain split runs K more shards of the same size, and the first N complete are merged; being built by round 54
affects: scale, identity, run-flow, slurm
issue: none
code: framework/runner/config.py, framework/runner/tools.py
---

# Spare shards (live)

## Now holds

- **`spares = K`** on `[errand]` or a configuration, beside `shards` or `shard_events`, adds K shards of the split's
  size after its N: `shard<N+1>` … `shard<N+K>`, each seeded as a shard is (its index in its generators' `replica`
  part). `events` stays what the merged point holds:

  ```toml
  events       = 10_000_000
  shard_events = 500_000      # 20 shards are the point
  spares       = 5            # 25 run; the first 20 complete are merged
  ```

- **Refused:** spares without a split (`spares need a plain split`), and a split whose shards differ in size
  (`spares need shards of one size`, with an `events` that divides evenly): the first N complete are merged, whichever
  they are, so each must hold as many.

## Decisions

- **V592 · Spare shards: merge the first N complete of N + K.** A slow or stuck seed no longer holds its point, its
  Run or a Slurm finish job. Only a plain split has spares (its shards differ only by seed); `combine` has none.

## Stable pages need

- scale: § Shards and combine gains spares.
