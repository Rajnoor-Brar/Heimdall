---
id: live-overhaul-spares
summary: a point's spare shards wait until nothing else is ready, and step in for a shard that fails for good
affects: verify
issue: I-261
---

# Spares go last

## Now holds

A point with `spares = K` runs K more shards than its quorum. On overhaul they wait:

- **`[runs] spares = "last"`** (the default, in `machine.toml` or `--runs`): a spare is handed out only when no other task is ready, under each `[runs] order`. A free worker then starts it, and the first shards complete to the quorum are merged, as before.
- **`"on_failure"`**: a waiting spare is never started, and the Run does not wait for it.
- **Stepping in:** when a needed shard fails for good (its tries spent; a retry is no failure) or is cancelled, the point's next spare takes a needed shard's place in the order, under either setting. The point's shards done, going and to come never number fewer than its quorum while a spare is left (`core.execution.quorum.step_in`). The Notice `shard.stepped_in` names both. A new overseer and a relaunch count the same way.
- **Slurm:** a spare that has not stepped in asks for no foreman job and keeps none.
- **Shown:** `--plan` and `status` say `2 spares, waiting`; the app says it in an open point's state.

Identities and seeds do not move: a merged point hashes every shard and `spares` whichever ran, and `merge.json` records which were merged. `work.db` is schema 2 (`tasks.spare`); a schema 1 file gains the column when a launch takes it up.
