# Design 27 · Spare shards: fan out X, merge the first Y that complete

Source: the developer's request of 2026-12-08: "configure a run to fan out X shards and use only Y. For a 10M event run,
fan out 15 1M shards and use the first 10 that process, so the whole run is not held hostage by one or two bad seeds."

Status: **approved 2026-12-08** (stage 2 exit). Nothing is built; the implementation round is next, on the developer's order.

## Context, read from the code

- **A plain split** is `shards = N` or `shard_events = S` (`config_model.shard_sizes`, `config_model.py:196`); `tools.units`
  (`tools.py:498`) makes each point a `Unit` of N shards `<point>/shards/shard<k>`. Shard k ≥ 2 differs from shard 1
  only by `k` in its generators' `replica` part (`tools.plan_unit`, `tools.py:567-574`): the shards differ only by seed.
- **A merged point's identity** holds its shards' identities in order, its merges and the tree (identity.md). Its merge
  tree (`tools._merged`) names every shard as an input.
- **When it merges:** `execute.merge_ready` (`execute.py:231`) merges only when *all* of a point's shards are complete
  (`execute.py:238`); the thread that ends the last shard merges, and the finish job's `merge_left` merges what a
  worker left. A failed shard fails its point (`run_points`, `execute.py:132`).
- **On Slurm** a worker takes shards in turn and runs several at once (slurm.md); another worker's shard is seen only
  by its lock and its markers. Nothing tells a worker that a shard it runs is no longer wanted.
- **A hang today** ends only by `stall_after` (a tool silent that long fails: `execute.py:420`) or the job's time. A seed
  that is slow but not silent (it still prints) holds its point until it ends, and with it the finish job.
- **An `append` merge** checks the merged count against its inputs' sum (`count` cause): the check holds for any subset.

## The design (recommended)

```toml
[cfgs.default]
events       = 10_000_000
shard_events = 1_000_000      # 10 shards of 1M are the point
spares       = 5              # 5 more of the same size run beside them; the first 10 complete are merged
```

- **`spares = K`** (beside `shards` or `shard_events`, on `[errand]` or a configuration): the split's N shards and K
  more of the same size, `shard<N+1>` … `shard<N+K>`, each seeded as a shard is (its k in the `replica` part). `events`
  keeps its meaning: what the merged point holds.
- **The quorum:** the point merges once N of its N + K shards are complete, those N in shard order. The thread or
  worker that completes the N-th merges it.
- **What is left** (recommended): a running shard of a merged point is stopped (the per-point stopper locally; on Slurm
  a worker checks the merged point's marker between polls and stops it), and one not started is passed over. Its
  attempt is kept with cause `spare`, which is not a failure.
- **Failure:** a shard's failure or stall fails the point only once fewer than N can still complete.
- **Identity:** the merged point's identity holds all N + K shards' identities and `spares = K`; the part is written only
  when K > 0, so **no existing point's identity changes**. Which N were merged is recorded in `merge.json` and
  `provenance.json` (the shards' tags), not in the identity: the identity is known before the run, the set only after.
  A complete point is skipped; `--rerun` may merge another set.
- **Said, not hidden** (transparent numbers): `--plan` prints `10 of 15 shards (5 spare)`; `heimdall runs` counts
  `10/10 (+2 spare stopped)`; the method record of a drawn curve says which shards made it.

**A caution for physics:** dropping the slowest seeds selects by run time. Where a generator's speed depends on the
events it draws (a hard phase-space region, a rare channel's unweighting), the dropped seeds are not a random sample, and
the merged result can lean. The record names the dropped shards so a check (one run with `spares = 0`) can be made.

## Options set aside

- `shards = 15, use = 10`: the same, but `events` would then be split over 15 and the 10 merged would hold only 2/3 of
  them, or `events` would mean the 15's sum: either reads wrong.
- **The set in the identity:** it cannot be known at planning, so nothing could be skipped or planned.
- **Lazy spares** (start a spare only when a shard fails, stalls or outlasts the others by a factor): saves CPU, but a slow
  seed is only known late, and the request was to fan out at once. A later option, not this design.

## The gate (asked and answered 2026-12-08: all four as recommended)

1. The setting's form: `spares = K` (recommended), or `shards = X, use = Y`.
2. What happens to the shards left when the quorum is met: stopped (recommended), or run to the end and kept
   unmerged (the library holds them; they cost CPU).
3. The scope: a plain split only (recommended), or also `combine = { replica = "append" }` (a listed seed quantity:
   which of the user's seeds were merged changes per run).
4. Identity as above: all shards and K, the merged set recorded only (recommended), and only for K > 0. An ask-first
   item (invariants): it touches what an identity hashes, though no existing point's.

Assumptions beside them: a failed or stalled shard is replaced by the quorum, not rerun; `stack` combines are untouched.

## Not yet specified

- The Slurm side: how a worker learns that a shard it runs is no longer wanted (read the merged point's `.complete`
  each poll is the first idea); the finish job's `merge_left` with a quorum.
- The library: a spare shard's entry, stopped, is incomplete, and another Run asking for that shard runs it again.

## Progress

- 2026-12-08: context read, design written, gate asked.
- 2026-12-08: the developer answered all four as recommended: `spares = K`; the rest stopped; a plain split only;
  the identity as proposed (all shards and K, only for K > 0; the merged set recorded, not hashed). Design approved.
- 2026-12-08: round 54 written from it: [implementation/54_spare_shards](../../implementation/54_spare_shards/00_Plan.md).
