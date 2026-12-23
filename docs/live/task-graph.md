---
id: live-task-graph
summary: what a task waits for as a rule on each need; a cancelled task fails what needs it; work.db's schema 3
affects: run-queue, run-control
---

# The task graph

**Now holds:**
- **What a task waits for is data:** each need has a rule in `work.db` (`deps.rule`), written by `graph.py`. `done`: it is done. `quorum`: with its fellows, as many are done as the point's quorum, a merge's shards. `ended`: it ended, however, a `sync`'s needs. `workdb.unmet` says why a task may not run; `workdb.fail_behind` fails what needs a task that will not be done, but where the rule lets it run all the same.
- **A task's end looks at what needs it,** not at every blocked task (`workdb.openable`): with 3,936 tasks blocked, 0.1 ms, where it was 73.
- **A task cancelled by an ask** (`runs -c TASK`, `c`) fails its point and what needs it, cause `upstream`, unless a spare can take a shard's place. The Run then ends. A shard cancelled because its point has its quorum still costs nothing.
- **A failed `pre` fails the points behind it** in `work.db` too: they stayed `open`.
- A need that names no task, and tasks that wait for each other, refuse the launch before anything is written.
- **`work.db` is schema 3.** A launch brings an older file up to it, its history kept; a reader takes 2 as it is. An older Heimdall refuses a file of 3.

**No longer holds:** the rules told apart by a task's stage in `workdb.transition` and the overseer. A Run whose task was cancelled waited for ever on what was behind it.

**Decisions:**
- **V763** A need has one of three rules, `done`, `quorum` or `ended`, kept on the edge. Heimdall derives every edge inside a Run; none is written by hand (design 36, D2). Gave up: a `needs` key on a tool, which could disagree with the chain.

**Stable pages need:** `run-queue`: the tasks' table (each need's rule), Recovery (schema 3). `run-control`: what `cancel` does to the rest.
