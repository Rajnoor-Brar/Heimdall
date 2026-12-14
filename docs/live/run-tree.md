---
id: live-run-tree
summary: a run as a tree (design 29, round 60): run manager, jobs, point workers, tools; state files overwritten, history appended; the watch reads state
affects: run-flow, live-runs, watching, slurm, outputs, views, events
issue: none
code: framework/runner/record.py, framework/runner/execute.py, framework/runner/point_live.py, framework/runner/paths.py
---

# A run as a tree (live)

## Now holds

- **A held point lock names its holder:** who holds a point's `.lock` is in `.lock.holder` beside it ({host, pid, since}), written whole and renamed in once the `flock` is had, and removed before it is let go. A reader that finds the lock held looks for the file, and the lock again, for up to 0.1 s; after that, what the lock file says (an older Heimdall wrote the holder there). A holder file a dead process left is read only while the lock is held. So no "pid ? on ?" (design 29 P1.1).
- **A running point's present is its `live.json`:** `points/<p>/live.json` in its records, beside `attempts.jsonl`, written whole every `[runs] live_every` seconds (5) by a thread of the point's own while it runs, and removed when it ends, before its attempt is recorded; a point that fails or is stopped leaves none. It holds the point, host, pid, attempt, since, at, its stage, each tool's phase, count, total, rate, time left and whether it runs, and the point's own: its slowest tool's (the most time left; a tool with no count gives its phase alone). A file that cannot be written is skipped; the run goes on (design 29 P1.2).
- **A point's history is sampled:** the run log keeps a tool's progress and running σ at most once a minute a tool of a point, the latest held one written before the tool's exit (as before; design 29 P1.3 asks no more).
- **`machine.toml` `[runs]`:** `live_every = 5`, `heartbeat = 10`, `lost_after = 180` (seconds), `stalled_after = 6` (a whole number of intervals). Each must be above 0; an unknown key is refused, naming the nearest. Only `live_every` is read yet.

## Stable pages need

- run-flow: the point lock and its holder file; a running point's `live.json`.
- environment: the `machine.toml` `[runs]` keys.
- outputs: `points/<p>/live.json` and `.lock.holder` in a point's records.
