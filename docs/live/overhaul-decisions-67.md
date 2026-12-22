---
id: live-overhaul-decisions-67
summary: the decisions made in round 67 (the overseer's handover at its time limit, what a leaving foreman holds)
affects: runner, slurm, watching
---

# Round 67 decisions

**Now holds:** what each decision below says, in the page it names. Round 66's: [66](overhaul-decisions-66.md).

**Decisions** (the implementer's, but where the developer is named):
- V726 · At its job's time limit the overseer submits its own script again and leaves; the next one goes on (the developer's choice, G24 a). The foremen's tasks run on meanwhile ([overhaul-handover](overhaul-handover.md)).
- V727 · `[slurm.overseer] stop_before` is `"5m"` by default, and a launch whose overseer's `time` is not two minutes longer than that is refused. `"0"` turns the handover off. `[slurm] stop_before` stays the foremen's alone.
- V728 · A paused Run is not handed over: a pause lives in the overseer, and the next one would start work again. An ask made during a handover, but a stop or a kill, waits for the next overseer.
- V729 · A foreman that ended while its Run had no overseer is `gone`, not `lost`, and does not count against `replace`: it had nobody to say `Bye` to. One cancelled while it was pending is lost as before.
- V730 · What waits for the overseer's job in Slurm (a sweep's next Run) is made to wait for its successor's.
- V731 · A foreman that waits for a first answer longer than `[runs] orphan_after` ends, as one that lost its overseer does.
- V732 · With `[slurm] spread`, an unanswered `squeue` or jobs of ours on every node of the partition that is up exclude no node and are said: a launch is not refused for it (a node a `constraint` rules out is still counted as one it may use) ([overhaul-slurm](overhaul-slurm.md)).
- V733 · With `[slurm] spread` the foremen are kept as many as they were: when they hold fewer cores than at their most and work is left, `sinfo` is asked again, once a minute at most.

**Stable pages need:** these decisions in the pages that own them.
