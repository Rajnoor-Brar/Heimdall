# Design 36: the task graph, its subtasks and what each waits for

Stage 2 of [work](../../../docs/rules/work.md). Source: the developer's requests of 2026-12-23: a task order that spreads work over points, a point's stages as subtasks of their own (as shards are), a dependency field, and specs for where shards, stages and points fan out and in. **Status: approved 2026-12-23, D1–D5 all (a); P1 to P3 being built on the branch `task-graph`.** A first attempt at the order alone, by a tracker beside the queue, is parked on the branch `task-order-parked`; its settings and tests are reused in phase 3, its tracker is not.

## Context (read from `main` at `87d1bd1d`, and measured)

- **The queue has a dependency table already.** `deps(task, needs)` in `work.db` (`core/execution/schema.sql`), filled by `core/tools/graph.py`. It holds one rule, "that task is done", and the exceptions are written by hand in four places:
  - `workdb.transition`: a merge ignores its shards' edges and counts the quorum instead; a `sync` takes failed needs as well.
  - `Overseer._ready_all`: nothing after the points is readied before `points.json` is written.
  - `Overseer._failed`: the cascade skips `sync`, and spares are counted apart.
  - `quorum.reached`: readies the merge.
- **A point has two kinds of subtask:** its shards and its merge. Its prepare (Sherpa, Herwig, MadGraph and Whizard have one) is a phase inside whichever shard comes first. The others wait on a file lock, each holding a worker slot (`worker._prepares`).
- **What that costs, simulated** (24 points of 12 shards, 12 workers, prepare 10 min, shard 5 min; a model, not a Run):

  | Order | All done | First point done | Worker-minutes waiting |
  |---|---|---|---|
  | today | 360 min | 15 min | 2,640 |
  | spread over points | 140 min | 135 min | 0 |
  | prepares first, then a point at a time | 140 min | 35 min | 0 |

  With no prepare all three end at 120 min, and the first point is done at 5, 115 and 15 min.
- **Readying is a scan.** Each finished task re-checks every blocked one: 73 ms for 96 points of 40 shards, all held behind a prepare, against 0.07 ms when only the finished task's own dependents are looked at. Today few tasks are blocked, so it does not show. With prepares as tasks it would.
- **A cancelled task strands what is behind it.** After `heimdall runs -c TASK`, what needs the task stays `blocked`, and a blocked task keeps the Run alive: it never ends. Shown by a test on `main`'s code; P1's rules end it.
- **A retry starts a unit from nothing.** `point.prepare` deletes every product of the chain, so a failed shower after MadGraph generates the events again.
- **The stages after the points are short where they were measured:** 0.3 min of a 22 min Run. Only one Run at hand had any.
- **Slurm needs no change to its count of work:** `submitter._foremen` counts blocked tasks beside ready ones.

## The graph, whole

Fan-out is `1 → N`, fan-in `N → 1`. **Now** is today's, **P** a phase below, **later** a spec that waits for its own order.

```
            pre
             │ 1 → every prepare, shard and plain point                          now
   ┌─────────┴──────────┐
prepare/sherpa      prepare/sherpa        one a cache entry                      P2
   │ 1 → N              │ 1 → N           N: the point's shards, and any other
 s1 s2 … sN (spares)  s1 s2 … sN             point that reads the same entry
   │ k of N → 1         │ k of N → 1                                             now
 merge                merge               one task: append, then stack, then
   │                    │                    what runs once on the merged
   └─────────┬──────────┘
             │ every point → 1            points.json written here               now
           post ─▶ stats ─▶ plot ─▶ report                                       now
```

| Join | From → to | Rule | Where |
|---|---|---|---|
| `pre` to all | 1 → N | done | now |
| a prepare to its units | 1 → N | done | P2 |
| a point's shards to its merge | k of N → 1 | quorum | now, as a rule in P1 |
| points to `post`, `stats`, `plot`, `report` | N → 1 | done | now |
| everything to `sync` | N → 1 | ended | now, as a rule in P1 |
| a chain's groups, one after another | 1 → 1 | done | later, S1 |
| one step to the points that share it | 1 → N | done | later, S2 |
| the points of one value to a tool | some → 1 | done | later, S3 |
| one configuration to another | Run → Run | done or ended | P4 |

## P1 · What a task waits for, as data

**`work.db`, schema 3:**

```sql
CREATE TABLE deps (
  task  INTEGER NOT NULL REFERENCES tasks,
  needs INTEGER NOT NULL REFERENCES tasks,
  rule  TEXT    NOT NULL DEFAULT 'done' CHECK (rule IN ('done','quorum','ended')),
  PRIMARY KEY (task, needs), CHECK (task <> needs)
) STRICT, WITHOUT ROWID;
```

| `rule` | Met when | A need that fails for good |
|---|---|---|
| `done` | it is done | fails the task, cause `upstream`; so does one cancelled by an ask |
| `quorum` | with its fellows: as many are done as the point's `quorum` says | fails the task once the rest cannot make the quorum |
| `ended` | it is done, failed, cancelled or spared | nothing: the task runs |

- `graph.Task.needs` becomes a list of `(name, rule)`. The quorum stays on the point's row, its one owner.
- One function, `workdb.met(conn, task)`, answers for all three. The exceptions in `transition`, `_failed` and `quorum.reached` go.
- When a task ends, only its dependents are looked at (`deps_needs` is indexed already). The whole scan stays for a launch and for recovery.
- `points.json` stays a gate of the overseer's own, since it is a file written, not a task.
- **An older `work.db`** is brought to 3 when a launch opens it: the tables rebuilt in one transaction, a merge's edges to its shards made `quorum`, a `sync`'s made `ended`. A reader opens 2 as it does now.
- **A cycle or a need that names no task** is refused when the graph is built, naming both.

**Verified when:** the state machine's property test passes with the three rules; a graph built today gives the same readied order before and after; a file of schema 2 with a half-finished point is upgraded and finished; the 73 ms measurement is under 1 ms.

## P2 · A prepare is a subtask of its point

- **Name:** `<point>/prepare/<tool>`, stage `prepare`, kind `chain`, no shard. One task a cache entry not yet filled, so none when it is.
- **Who needs it:** every unit that reads the entry, whichever its point. It is named for the first of them in the sweep's order.
- **What runs:** a worker's `prep` with that one step, then the entry's stamp, then `done`. It writes no `.complete` and never makes its point `complete`. Its log is `points/<point>/<tool>:prepare.<try>.log`, the name it had.
- **Its folder and card:** the prepare reads the card its unit writes, so the task writes that card in the entry it fills, `given/`: built so, as another Run may hold the point's folder. It takes no unit's lock.
- **Not one of its own:** a point with `[errand] commands`, which run in its folder first and may write what the prepare reads. It prepares inside itself, as before.
- **The file lock stays.** Another Run may fill the same entry; then the task waits, finds the stamp and is done.
- **A unit still checks the stamp.** If the entry was cleaned since, it fills it itself, as now.
- **A failure** fails the prepare once, with its own log, and all that needs it by `upstream`: today each shard fails in turn, each after its own try.
- **Seen:** a line of its own in the console, `status` and `log`; the point reads `preparing` until it ends. `stage_weights` gains `prepare`, default 0.05, left out of a Run that has none, as other stages are.
- **Not touched:** what a point's identity holds, the entry's key, seeds. No point reruns and no program is rebuilt.

**Verified when:** on a fake generator with a slow prepare, 3 points of 3 shards on 3 workers: the three prepares overlap, each entry is filled once, no shard waits in a slot; a failing prepare ends the Run with one failure and the rest `upstream`; a killed worker's prepare is done again; the same on the emulated Slurm. Then a small Sherpa Run in a scratch work dir.

## P3 · The order

`task_order` in `[local]` and in `[slurm]`, default `prepare_balanced` in both. `[runs] order` is refused, naming the new key.

| Value | Hands out, after any ready merge |
|---|---|
| `sequential` | the point furthest on: its prepare, then its shards |
| `point_balanced` | the point with the fewest shards completed, then the fewest running |
| `prepare_balanced` | prepares that more than one task waits for, then as `sequential` |

A failed or running shard is not counted as completed. A spare is handed out only when no needed shard is ready or still held behind a prepare.

**Verified when:** each order's picks on a fixed queue; the end-to-end test of P2 under each.

## P4 · A configuration that needs another

Inside a Run, Heimdall derives every edge from the chain, the shards and the stages, so there is nothing to write. What it cannot know is that one configuration's Run is to wait for another's:

```toml
[cfgs.nominal]
[cfgs.variations]
needs = "nominal"                    # its Run starts once nominal's is done
# needs = { nominal = "ended" }      # or however it ended
```

- It takes P1's words, `done` and `ended`. A list names several.
- `heimdall run variations` with `nominal` not complete refuses, naming it and `--with-needs`, which runs both in order.
- `sweep_runs` orders its Runs by it. Today a failed Run never stops the next (`core/execution/chain.py`); with `needs` it does, for the ones that need it.
- It is in no identity: it says when, not what.
- **As built:** `done` also asks that its last launch ended `done`. On Slurm the chain's jobs still follow one another by `afterany`; the waiting overseer reads its need's end as it begins, so a stopped Run has a record that says why.
- `heimdall run … --plan` prints the graph for the first time: each kind of task, how many, what it waits for.

Design 33's `after` (a launch that follows another) stays what it is: an order between launches, whatever they are.

## Later, each on its own order

**S1 · A chain's groups as subtasks:** in the [bucket list](../../Bucket_List.md).

**S2 · One step shared by several points.**

```toml
chain = [{ shared = ["madgraph"] }, ["shower", "rivet"], "yd2rt"]
```

- One unit for each distinct reading of the shared step, and every point whose step reads the same needs it. `{ before }` is the case where all points share one.
- **It changes the physics of a comparison:** points on the same events are correlated. A ratio's errors are computed as uncorrelated (`painter/figures/derive.py`), so between two such points they would be wrong, usually too large. The stats' method record would have to say so.
- Only configurations that write `shared` get new identities.

**S3 · A tool over some of the points.** `{ after = ["fit"], by = "pdf" }`: one task a value of `pdf`, needing that value's points only. For merging, `combine` does this already.

**Not proposed:** a page or a stat set that waits only for its own points. It would show pages earlier and save next to nothing on what was measured.

## The gate

**Answered 2026-12-23:** D1 (a) · D2 (a) · D3 (a) · D4 (a), kept in the [bucket list](../../Bucket_List.md) · D5 (a).

- **D1 · When a prepare is a task.**
  - (a) **Recommended.** Whenever its entry is not filled. One rule, and it always has its own line, log and failure.
  - (b) Only when more than one task waits for it. A plain point then prepares inside itself, as now.
- **D2 · Dependencies written by hand.**
  - (a) **Recommended.** Between configurations only (P4). Inside a Run they are derived, and `--plan` shows them.
  - (b) Also on a tool, `needs = ["other"]`. It repeats what the chain's order and `input` say, and the two can disagree.
  - (c) None: P4 is dropped, and the table of P1 is internal.
- **D3 · What is built now.**
  - (a) **Recommended.** P1 to P3, one round. P4 after it, by itself.
  - (b) P1 to P4 in one round.
- **D4 · S1, steps as subtasks.**
  - (a) **Recommended.** Its own design after this round, when a chain with files between groups is in real use.
  - (b) Designed now, and built with this.
- **D5 · S2, steps shared by points.**
  - (a) **Recommended.** Not until a study asks for it, since it makes points correlated.
  - (b) Designed now, with how the statistics treat it.

**Assumptions, unless corrected:** the names and default of `task_order` as agreed on 2026-12-23. A failed point still stops `stats` and `plot`. A merge stays one task (1.7 s and 3.1 s on average in the Runs measured). It lands on `main` only while no Run is live from that checkout, since a live overseer's new workers would load the new code.

## Phases

| Phase | Files | Size | Blocked by |
|---|---|---|---|
| P1 rules | `schema.sql`, `workdb.py`, `quorum.py`, `overseer.py`, `graph.py` | M | D2 |
| P2 prepare | `graph.py`, `worker.py`, `point.py`, `overseer.py`, `progress.py`, `config.py`, the watcher and console rows | M, in two commits | P1, D1 |
| P3 order | `order.py`, `sizing.py`, `initiator.py`, `settings.py`, `run.toml` | S | P2 |
| P4 needs | `config.py`, `chain.py`, `cli/run.py`, `printers/plan.py` | M | P1, D2, D3 |

Each phase's live doc goes in its commit. `run-queue`'s table, its Order bullet and its states will need the change at the next crystallise.

## Always / Never

- **Always:** one owner of "may this run", in the queue. What a view says a task waits for is read from `deps`, never worked out again.
- **Never:** an identity, a seed or a prepare entry's key changed by this design (S1 to S3 aside). A shard's slot held to wait for another task.

## Progress

| Phase | Status |
|---|---|
| gate | answered 2026-12-23 |
| P1 | built, `27d2ed48` (V763) |
| P2, P3 | built, `825ea735` (V764, V765); the emulated Slurm's 4 passed; the real generators' 9 passed, real Sherpa's prepare seen as its own task |
| P4 | built (V766) |
