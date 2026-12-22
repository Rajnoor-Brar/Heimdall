# Round 67 · Implementation notes

Decisions taken on the way, each with what it costs if wrong. The lasting ones are V726 to V733 (`docs/live/overhaul-decisions-67.md`, on `overhaul`).

- **`stop_before` is `"5m"` by default**, so an overseer's job of 5 minutes or less is refused, the hint naming the key. Wrong: short test Runs on a cluster need `stop_before = "0"`.
- **A paused Run is not handed over.** A pause lives in the overseer; the next would start work again. Wrong: a Run paused past its overseer's limit ends `lost`, as before.
- **Asks during a handover** (pause, resume, cancel, foremen) wait for the successor; a stop or a kill acts at once. Wrong: such an ask is late by the successor's wait in the queue.
- **A foreman that ended while there was no overseer is `gone`**, and does not count against `replace`. Wrong: a real loss in that window is not counted.
- **`runs --jobs N` is carried to the successor**, and jobs waiting `after*` the overseer's are re-pointed to the successor's.
- **With `spread`, the fleet is kept up** (V733): `sinfo` is asked again, once a minute at most, when the foremen hold fewer cores than at their most and work is left. Before, a node lost to a foreman could stay unused.
- **The drill `successor`** uses 12 shards and a 30 s limit on the emulation, 240 s on a cluster.
- **P0b's review** was a subagent with a fresh context, not a session of its own. Wrong: it shares the model that wrote the code, though not its reasoning.
- **`framework/COPIED.toml`**: four blobs recorded (`bffbba8e`); the merge `b4617217` had ported the files and not the blobs.
- **P1a ran while P0b did**: it uses the rewrite script and planning, which P0a does not change.
