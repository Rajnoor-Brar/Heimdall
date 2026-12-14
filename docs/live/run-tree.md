---
id: live-run-tree
summary: a run as a tree (design 29, round 60): run manager, jobs, point workers, tools; state files overwritten, history appended; the watch reads state
affects: run-flow, live-runs, watching, slurm, outputs, views, events
issue: none
code: framework/runner/record.py, framework/runner/execute.py
---

# A run as a tree (live)

## Now holds

- **A held point lock names its holder:** who holds a point's `.lock` is in `.lock.holder` beside it ({host, pid, since}), written whole and renamed in once the `flock` is had, and removed before it is let go. A reader that finds the lock held looks for the file, and the lock again, for up to 0.1 s; after that, what the lock file says (an older Heimdall wrote the holder there). A holder file a dead process left is read only while the lock is held. So no "pid ? on ?" (design 29 P1.1).

## Stable pages need

- run-flow: the point lock and its holder file.
