# P2 `heimdall runs --clean`

Remove ended history from the run registry before its 30 days are up. Whole chains only (gate 1).

## Context (read 2026-12-01)

- The registry: `<Himinbjorg>/runs/<id>.json`, with `<id>.log`, `<id>.control.json` and `<id>.queue.json` beside it ([live runs](../../../docs/stable/internals/live-runs.md)). It is live state that every checkout reads (invariants: "`runs/` … live too").
- Pruning exists already: `runs.prune` (`runs.py:471`) removes this user's chains whose every attempt finished `KEEP_DAYS` (30) ago, with their logs and asks. A path an entry names is never deleted (V191). **`--clean` is that function with another edge and filters, not a new mechanism.**
- Chains: `runs.chain_of` links attempts by `chain`, else by `resumed_by` both ways. Removing one attempt alone would break a later attempt's `attempts:` line and `--again` by the run's id. Hence whole chains only.
- Queues: a waiting run reads the entry it waits behind (`jobqueue.wait_turn`, `jobqueue.py:127`). An ended run with a live follower is still needed: a follower that cannot read its predecessor reads it as gone. So a chain any live run is queued to, or was dispatched from, is kept.

## Design

- `heimdall runs --clean [--older DAYS | --all] [--state S[,S]] [--keep-logs] [--plan] [--yes]`.
- **Selection:** this user's chains whose every attempt ended (not live, queued, held or paused), whose last end is older than the edge (gate 2 Q3), and whose latest attempt is in `--state` when given. A chain that any live entry names (`queued_to`, `queue`, `resumed_by`) is kept, and the listing says why.
- **What goes:** each attempt's `.json`, and its `.log` unless `--keep-logs`, and its `.control.json` and `.queue.json`. Never `records/`, never a path an entry names (V191, as in `prune`).
- **Flow:** the selection is printed first, as `--plan` prints it: a line a chain, with its id, state and end, and the `--again` commands it ends (gate 2 Q4). Then `type clean to remove N runs`, unless `--yes`. With `--plan` it stops after printing. Removal goes through `runs.prune`'s remover, refactored to take the selection, so there is one deleter.
- **Read-only root** (an image): refused, saying the registry is read-only.

## Checks

- A scratch registry with a 3-attempt chain (done), a paused chain, a queued follower of an ended run, and a lost run. `--clean --all` removes the done chain and the lost one, keeps the paused chain and the followed run, and says why each is kept.
- `--plan` removes nothing (the file list before equals the list after).
