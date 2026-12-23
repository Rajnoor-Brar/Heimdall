---
id: live-task-graph
summary: what a task waits for as a rule on each need; a tool's prepare as a task of its own; task_order; a cancelled task fails what needs it; work.db's schema 3
affects: run-queue, run-control, run-flow, caches, stages, scale, slurm
---

# The task graph

**Now holds:**
- **What a task waits for is data:** each need has a rule in `work.db` (`deps.rule`), written by `graph.py`. `done`: it is done. `quorum`: with its fellows, as many are done as the point's quorum, a merge's shards. `ended`: it ended, however, a `sync`'s needs. `workdb.unmet` says why a task may not run; `workdb.fail_behind` fails what needs a task that will not be done, but where the rule lets it run all the same.
- **A task's end looks at what needs it,** not at every blocked task (`workdb.openable`): with 3,936 tasks blocked, 0.1 ms, where it was 73.
- **A task cancelled by an ask** (`runs -c TASK`, `c`) fails its point and what needs it, cause `upstream`, unless a spare can take a shard's place. The Run then ends. A shard cancelled because its point has its quorum still costs nothing.
- **A failed `pre` fails the points behind it** in `work.db` too: they stayed `open`.
- **A prepare is a task of its own,** `<point>/prepare/<tool>`, stage `prepare`, when its cache entry is not filled. Every shard and point that reads the entry needs it, whichever its point; it is named for the first of them. So no worker waits on another's prepare, and one that fails does so once, with all that needs it.
  - It reads its cards from the entry's `given/`, writes nothing in a point's folder, and takes no point's lock. Its log is `points/<point>/<tool>:prepare.<try>.log`, as it was. The entry's own lock still keeps another Run out.
  - A point with `[errand] commands` prepares inside itself: they run in its folder first, and may write what the prepare reads. So does one whose entry was cleaned since the launch.
  - The point reads `preparing` in the console meanwhile; `show` and `log` count a prepare that failed among its attempts. `stage_weights` has `prepare`, left out of a Run with none.
- **`task_order`,** in `[local]` and in `[slurm]`, says which point's work a free worker takes next: `sequential`, `point_balanced` or `prepare_balanced`, the default. `heimdall explain local.task_order` says what each does. A waiting spare is not handed out while a needed shard still waits for its prepare.
- No identity, seed or prepare entry's key changed: no point reruns.
- A need that names no task, and tasks that wait for each other, refuse the launch before anything is written.
- **`work.db` is schema 3.** A launch brings an older file up to it, its history kept; a reader takes 2 as it is. An older Heimdall refuses a file of 3.

**No longer holds:** `[runs] order`, refused, naming `task_order`; its `longest_first` and `file` are gone. The prepare inside whichever shard came first, the others waiting in their slots. The rules told apart by a task's stage in `workdb.transition` and the overseer. A Run whose task was cancelled waited for ever on what was behind it.

**Decisions:**
- **V763** A need has one of three rules, `done`, `quorum` or `ended`, kept on the edge. Heimdall derives every edge inside a Run; none is written by hand (design 36, D2). Gave up: a `needs` key on a tool, which could disagree with the chain.
- **V764** A prepare is a task whenever its entry is not filled, though one point alone waits for it: one rule, and always its own line, log and failure (design 36, D1). Its cards go in the entry, `given/`. Gave up: writing them in the first shard's folder, which another Run may hold.
- **V765** `task_order` belongs to the machine's table, `[local]` or `[slurm]`, as how many workers there are does. `point_balanced` counts shards done, not those begun (the developer's word). Gave up: `longest_first` and `file`.

**Stable pages need:** `run-queue`: the tasks' table (each need's rule, the prepare), Order, Recovery (schema 3). `run-flow`: One point (`prep`), Points at once (two units that need one entry). `caches`: who fills an entry, `given/`. `stages`: `prepare`. `scale` and `slurm`: `task_order`. `run-control`: what `cancel` does to the rest.
