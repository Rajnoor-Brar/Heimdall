---
id: live-phases
summary: configuration then execution: cards checked for a covering set of points, the rest at a point's start
affects: run-flow, run-queue, live-runs, cluster, watching
---

**Now holds:** planning a run reads each tool's cards (`[checks] card`, Pythia's `App_PythiaCheck`) for a covering set of its points only (`tools.covering_points`): the fewest, chosen greedily, whose values include every value of every swept quantity, so a line one value writes is refused before anything runs, as before. Every other point is marked (`PointPlan.card_checked = False`) and its cards are read at its start (`execute._run_point`, before `prepare` and any tool): a rejected line fails that point, cause `card` (no tool blamed), its attempt's message naming the line and its source, and the other points run. `paths.find_work` answers once a process for a start and a `$HEIMDALL_WORK` (`paths.forget_work` forgets; `heimdall setup` and `migrate --names` do, once they make or rename a marker). A 480-point configuration's `--plan` takes about 2.4 s, from 23.6 s. No identity or seed changes: `card_checked` is the plan's, not an identity part.

**No longer holds:** every point's cards are read in planning.

**Decisions:**
- **V329** The covering set is greedy (the point adding most unseen (quantity, value) pairs, the lowest index on a tie); a line only a combination of values writes is caught at that point's start, not in configuration.
- **V330** A card rejected at a point's start is the attempt's cause `card`, like `prelim` a cause with no tool blamed.

**Stable pages need:** [run-flow](../stable/internals/run-flow.md): the card check of the covering points in planning, the rest at a point's start.
