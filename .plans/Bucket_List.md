# Bucket list

Things to plan some day, not work that is open: [Issues](Issues.md) holds that. An entry says what, why, what is known already, and what would bring it up. Taken up, it becomes a design plan and leaves this list.

## A chain's steps as tasks of their own

- **What:** each group of a chain that a file joins to the next (MadGraph, then shower and Rivet) is a subtask of its point or shard, `<unit>/steps/<k>`, waiting for the one before. Groups joined by a FIFO stay one task.
- **Why:** a retry starts a unit from nothing (`point.prepare` deletes every product of the chain), so a failed shower makes MadGraph's events again. And a unit holds its busiest group's cores for its whole length.
- **Known:** the queue can say it already, one step needing the last by the rule `done` (design 36, P1).
- **Not known:** what marks a step complete, since `.complete` is a point's; who holds the unit's lock between two steps; how the step's product is known to be whole after a crash.
- **Comes up when:** a chain with files between its groups is in real use, or a study loses hours to such a retry.
- **From:** design 36's S1, answered 2026-12-23 (D4 a).
