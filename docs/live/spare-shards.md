---
id: live-spare-shards
summary: spare shards (V596): `spares = K` beside a plain split runs K more shards of the same size, the first N complete are merged and the rest stopped; built by round 54
affects: scale, identity, run-flow, slurm
issue: none
code: framework/runner/config.py, framework/runner/tools.py, framework/runner/quorum.py, framework/runner/execute.py, framework/runner/stopping.py, framework/runner/cluster.py, framework/runner/cluster_watch.py, framework/runner/watch_reducer.py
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
  (`spares need shards of one size`, naming the `events` below and above that divide evenly, or `spares = 0` there).
  A configuration whose events fit in one shard (an errand's `shard_events` and `spares` inherited by a test of
  10,000 events) is one shard of its events and K spares of that size.
- **The quorum:** the point merges once N of its shards are complete, the first N complete in shard order
  (`quorum.chosen`); its merges read only theirs (`quorum.merged_for`). Whoever completes the N-th merges it, as the
  last shard's runner did; the finish job's sweep merges one left.
- **The rest:** once the point is merged, its shards still running stop as **spares** (in the same run at once; in
  another process, a Slurm worker, when it next reads the point's marker, at most every 30 s), and those not begun are
  passed over. A spare's attempt is kept: verdict `stopped`, cause `spare`, "a spare: its point merged without it". It
  is neither a failure nor a stop of the run.
- **Failure:** a shard that fails or stalls fails its point only once fewer than N of its shards can still complete.
- **A merged point runs none of its spares again**; with N shards complete and the point not merged, a run merges it
  and runs no more shards. `--rerun` reruns every shard and may merge another set.
- **Identity:** a point with spares holds every shard's identity and `spares: K`; with K = 0 nothing changes, so no
  existing point reruns. Which N were merged is recorded, not hashed: `merge.json`'s `quorum`, `used` and each shard's
  `merged`; `provenance.json`'s `shards_merged` and `spares`; a page document's member entry's `merged_shards`.
- **Said:** `--plan` heads the tree `…, 20 of them merged: the first 20 complete of 25 (5 spare)` and marks each spare
  shard `spare:`. `heimdall status` counts `(25 shards, 5 spare)`; a Slurm submission's progress counts the shards it
  merges and their events, `20/20 shards (+5 spare)`. A submission runs no spare of a point already merged.
- **Watched:** `heimdall run` and `heimdall runs -w` (a Slurm submission's too) end a stopped spare's block `spare`,
  in yellow, and count it in its own group, `spare`, never `failed`.

**A caution for physics:** the dropped shards are the slowest. Where a generator's speed depends on what it draws (a hard
phase-space region, a rare channel's unweighting), they are not a random sample of seeds, and the merged result can
lean. Compare once against a run with `spares = 0`; `merge.json` names which were dropped.

## Decisions

- **V596** **Spare shards: merge the first N complete of N + K.** A slow or stuck seed no longer holds its point, its
  Run or a Slurm finish job. Only a plain split has spares (its shards differ only by seed); `combine` has none. The
  merged set is recorded, not in the identity: the identity is known at planning, the set only once N are complete.

## Stable pages need

- scale: § Shards and combine gains spares.
- identity: a merged point's parts gain `spares` when it has them.
- run-flow: § Combine, the quorum.
- slurm: a worker stops a spare; the progress line.
- runner: rank 3's row names `quorum.py` (done: test_docs checks the table); its words could say what it holds: a point's spare shards, which it merges, when a running one is no longer wanted.
