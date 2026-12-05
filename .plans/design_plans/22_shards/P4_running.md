# P4 · Running: shards scheduled, merged, resumed

## The work

- **The unit that runs is a shard.**
  - `run_points` takes shards: `parallelism`, the live `--jobs` cap and `core_weight` (concurrency round) count shards.
  - A cluster submission's array has a task per shard; design 19 P2's workers pull shards.
  - Each shard has its own `PointLock`, `.complete`, attempts and history.
- **The concurrency audit's K1** (completeness read again once the lock is held): applied to shards. If that round has not built it yet, it is built here.
- **Merging.** A point's merges run as soon as its shards are complete, level by level, then the groups that run once, then the point's `.complete`.
  - A merge's count check is that its output's event count equals the sum of its inputs' (Rivet's `_EVTCOUNT`, as the merge folder's `[identity] event_count` says), under `append`. Under `stack`, each component's count is recorded.
  - A merge that fails leaves the shards complete; a rerun merges again.
- **Resume.** A failed shard reruns alone. A stop or a pause resumes the shards not complete, then merges. `--rerun` of a point reruns its shards (library entries replaced for every Run that links them, as today) and merges.
- **Records:**
  - `records/…/points/<point>/` holds the point's merge record (`merge.json`: the tree, each shard's identity, events, seed and σ, each handler's command, the merged σ and events), its attempts and its `.complete`;
  - `shards/<tag>/` holds each shard, linked to its library entry.
- **Results:** `results/…/points/<point>/` holds the merged products, `shards/<tag>/` each shard's.

## Checks

- Tests with a fake chain (the existing fixtures' real types):
  - a failed shard reruns alone and the point merges once it completes;
  - a stop resumes;
  - merged counts are the sum under `append`;
  - `stack` records each component's count;
  - a second session skips a shard another completed (K1);
  - `merge.json`'s fields.
- The slow suite's combine and seed-sweep runs.

Blocked by: P3. With the concurrency round: K1.
