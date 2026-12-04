---
id: live-drawing
summary: drawing as jobs: one graph a pass, one forkserver pool a command, the budget, failures and stops
affects: plot-backends, plot-stage, plots-statistics, plots-summary, events
issue: none
---

# Drawing as jobs (live)

## Now holds

- **A pass's jobs** (round 41 P1.1, `framework/draw/graph.py`): a `Job` is one thing drawn or typeset. A `py` job calls a function in a worker (`Call`: a plugin file loaded there by path, or a dotted module); a `cmd` job runs one or more argv in order. It names the jobs it `needs`, the files it `writes`, its `group` (`plot:<set>`, `stats:<set>`, `report:<drawing>`) and its `cost`. Its `after`, a callable kept in the parent, adds jobs once it is done.
- **A `Graph`** refuses a duplicate id, a need that is no job, a cycle and two jobs writing one file, each naming its jobs, and checks what an `after` adds against the whole graph. Its jobs are ready by group in the order listed, the costliest first within one, ties as listed.
- `framework/draw/` imports the standard library and the runner's rank-0 `errors`, `plugins` and `fileio`, nothing else.

## Decisions

- **V542** Compute, then draw: what a pass draws is a graph of jobs, run through one pool a command. The order is the groups' as listed (a set finishes before the next starts), the costliest job first within one, so the long pages do not finish last.

## Stable pages need

- `plot-backends`: drawing as jobs: the graph.
