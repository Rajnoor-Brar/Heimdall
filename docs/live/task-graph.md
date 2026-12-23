---
id: live-task-graph
summary: what a task waits for, as a rule on each need; a prepare as its own task; task_order; needs between configurations; what a cancelled task fails; work.db's schema 3
affects: sweeps, run-queue, run-control, run-flow, caches, stages, scale, slurm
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
- **A configuration may need another's Run:** `needs = "nominal"`, a list, or `{ nominal = "ended" }`, in its `[cfgs.<name>]`. `done`: every point complete as configured now, and its last launch ended `done`. `ended`: it ended, however.
  - `heimdall run` refuses while one is not there, naming it. `--with-needs` runs those first, whole, and only those.
  - Several configurations in one command go in the order this asks for, their own order otherwise. One whose need did not end `done` is never started: its Run ends `stopped`, the cause in `heimdall runs`, and so does what needs it in turn. The rest go on, as before. On Slurm the waiting overseer reads it as its job begins.
  - `extends` hands `needs` on; `[]` is none. A circle, or a name that is no configuration, is refused as the file is read.
- **`--plan` ends with the task graph:** each kind of task a launch would make, how many, and what it waits for; what `needs` asks, and whether it is met.
- No identity, seed or prepare entry's key changed: no point reruns.
- A need that names no task, and tasks that wait for each other, refuse the launch before anything is written.
- **`work.db` is schema 3.** A launch brings an older file up to it, its history kept; a reader takes 2 as it is. An older Heimdall refuses a file of 3.

**No longer holds:** `[runs] order`, refused, naming `task_order`; its `longest_first` and `file` are gone. The prepare inside whichever shard came first, the others waiting in their slots. The rules told apart by a task's stage in `workdb.transition` and the overseer. A Run whose task was cancelled waited for ever on what was behind it.

**Decisions:**
- **V763** A need has one of three rules, `done`, `quorum` or `ended`, kept on the edge. Heimdall derives every edge inside a Run; none is written by hand (design 36, D2). Gave up: a `needs` key on a tool, which could disagree with the chain.
- **V764** A prepare is a task whenever its entry is not filled, though one point alone waits for it: one rule, and always its own line, log and failure (design 36, D1). Its cards go in the entry, `given/`. Gave up: writing them in the first shard's folder, which another Run may hold.
- **V765** `task_order` belongs to the machine's table, `[local]` or `[slurm]`, as how many workers there are does. `point_balanced` counts shards done, not those begun (the developer's word). Gave up: `longest_first` and `file`.
- **V766** `needs` is between configurations of one errand file, written by hand, as nothing else says it. It is judged by the Run as it is configured now, so a changed one is not done. Gave up: starting a configuration whose need failed, and running an unmet need without being asked, which may be hours of work.

**Stable pages need:** `run-queue`: the tasks' table (each need's rule, the prepare), Order, Recovery (schema 3). `run-flow`: One point (`prep`), Points at once (two units that need one entry). `caches`: who fills an entry, `given/`. `stages`: `prepare`. `scale` and `slurm`: `task_order`. `sweeps`: `needs`. `run-control`: what `cancel` does to the rest.
