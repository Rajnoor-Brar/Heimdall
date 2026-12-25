# Design plans

Stage 2 of [work](../../docs/rules/work.md)'s pipeline, one folder a plan, in the order they are built.

| Plan | Folder | Status | Rounds |
|---|---|---|---|
| 13 wrap-up | left `.plans/` at round 13's close; in git at `99c0194`'s parent | approved 2026-11-29 | 13–20 |
| 14 config forms | left `.plans/` at its close; in git at `5867e92`'s parent | approved 2026-11-30, closed 2026-11-30 | 01–04 |
| 15 records | left `.plans/` at round 21's close; in git at its commit's parent, with the audit `.plans/audits/records/` | approved 2026-11-30, closed 2026-11-30 | 21 |
| 16 matplotlib only | left `.plans/` at rounds 25–35's close; in git at that commit's parent | approved 2026-11-30, closed 2026-12-02 | rounds 22–35 |
| 17 runs control | left `.plans/` at rounds 36–37's close; in git at that commit's parent | approved 2026-12-01, closed 2026-12-02 | 36 (and its small items) |
| 18 command groups, archive | left `.plans/` at rounds 36–37's close; in git at that commit's parent | approved 2026-12-01, closed 2026-12-02 | 37 |
| 19–28 (but 24) clusters and sites; statistics decoupled; colour maps; shards; plot inputs and scopes; plot input formats; the stats views layout; spare shards; one recipe system | left `.plans/` at the close of 2026-12-13; in git at that commit's parent | approved 2026-12-02 to 12, closed 2026-12-13 | 38–46, 49–58 (records in [Notes](../Notes.md#rounds)) |
| 24 watching a Slurm submission | left `.plans/` at round 50's P0.2; in git at that commit's parent | approved 2026-12-07, closed 2026-12-08 | 47 (Slurm watch; its record in [Notes](../Notes.md#round-47-watching-a-slurm-submission-2026-12-07-to-08-stages-3-to-5)) |
| 29 a run as a tree (run manager, jobs, point workers; state up, asks down; the watch reads state) | left `.plans/` at round 60's close; in git at that commit's parent | approved 2026-12-14, closed 2026-12-14 | 60 (its record in [Notes](../Notes.md#rounds)) |
| 31 the overhaul (staff, records, logstreams, watcher and app, the framework's tree) | left `.plans/` at the close of rounds 67 and 68; in git at that commit's parent | approved 2026-12-19, closed 2026-12-23 | 61–67 ([index](../implementation/00_Index.md#design-31s-rounds-the-overhaul)) |
| 32 threads per tool, declared by the tool's folder | [32_threads/](32_threads/00_Plan.md) | written 2026-12-20, shelved the same day (T1–T4 unanswered) | none until taken up |
| 33 the machine's launches, and the queue for its cores | [33_registry/](33_registry/00_Plan.md) | written 2026-12-22 (round 66 P12c); R1–R7 answered, all (a); not built | 69 (not written) |
| 34 the app, from the prototype | left `.plans/` at the close of rounds 67 and 68; in git at that commit's parent | approved 2026-12-22, closed 2026-12-23 | 68 |
| 35 the editor plugins (one service, VS Code, Zed, the look) | [35_editor/](35_editor/00_Plan.md) | written 2026-12-23, reworked 2026-12-25 after a viability check; I-354's answer and the approval open; not built | two, not written: 0–D, then E and F |
| 36 the task graph (what a task waits for, a prepare as a subtask, `task_order`, `needs` between configurations) | [36_task_graph/](36_task_graph/00_Plan.md) | approved 2026-12-23, D1–D5 all (a); built, P1–P4, on the branch `task-graph`; not merged until the developer says so | none: built from the design |
