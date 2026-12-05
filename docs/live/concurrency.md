---
id: live-concurrency
summary: concurrent sessions and cores: a point re-checked under its lock, --here beside a live submission, the prepare wait, usable cores, core_weight, the bus's writers
affects: scale, run-queue, cluster
code: framework/runner/execute.py, framework/runner/site.py, framework/runner/events.py
issue: none
---

# Concurrency and cores (live)

## Now holds

- **A point is read again under its lock** (round 45 P1.1, the concurrency audit's K1). `run_points` reads which points are complete once, before any runs. `run_point` reads it again once it holds the point's lock: a point another session completed meanwhile ends `held`, with "completed in another session: skipped", and its library link is made as for a twin. `--rerun` still runs it (`record.stale`). A twin of this run whose entry is complete comes from the library, under `--rerun` too.
