---
id: live-overhaul-handover
summary: the overseer's own time limit on Slurm: it submits its script again and leaves, the next one goes on; what the readers say meanwhile
affects: runner, slurm, watching
---

# The overseer hands over at its time limit

A Run on Slurm may last longer than its overseer's job. The rest of a launch there: [overhaul-slurm](overhaul-slurm.md).

**Now holds:**
- `[slurm.overseer] stop_before` (`"5m"`) before that job's end, by `SIGUSR1` or `SLURM_JOB_END_TIME`, the overseer hands the Run over. It gives out and submits nothing more, takes back what `f00` holds (no try spent), submits `run/overseer.sbatch` again and appends its `submitted` line, `by = "overseer"`. It publishes `work.db` and ends 0. `singleton` holds the new job until this one has ended.
- A refused `sbatch` is tried again every 15 s, the second time without `spread`'s exclusion; a job Slurm took all the same (`squeue --name`) is the successor, and no second is submitted. An overseer that starts for a launch that has ended (an `end` line) does nothing and ends 0. With 10 s left it is a Failure `overseer.no_successor`; `heimdall run` again goes on from there.
- The next overseer starts as a requeued one does. The foremen run their tasks on, hold what they have to say, and join it by `live/endpoint`; one that waits for an answer longer than `[runs] orphan_after` ends (an idle one on another node, which only waits for work, at its own time limit). A foreman that ended meanwhile is `gone` (`foreman.ended_away`; Slurm is asked at once about one that was leaving), is replaced, and does not count against `replace`.
- Until it starts, `runs` lists the Run as `waiting` (`for its overseer: job N`), and `runs <AER>`, `runs -w` and `run --wait` say `waits for its overseer (job N)`. `runs -s` and `-ss` then cancel that job and the foremen's, and end the Run there; if the job has just started, it reads the ask itself. If that job ended before it began, they say `its next overseer (job N) ended <state>`, asked of `sacct` once a minute: run it again.
- A stop, a pause and a finished Run hand nothing over. A Run paused through its overseer's time limit ends lost, as before.
- Jobs of yours that wait for the overseer's (`afterany`, a sweep's next Run) are made to wait for the new one (`squeue -o %E`, `scontrol update`); one that could not be is a Warning `overseer.follow_on`.
- The overseer's `time` is to be at least two minutes longer than its `stop_before`, else planning refuses the launch: Slurm may send the signal a minute early, and before Python runs it would end the job. For a Run sure to end in a few minutes: `[slurm.overseer] stop_before = "0"`.

**No longer holds:** a Run ends `lost` when its overseer's job reaches its time limit.

**Stable pages need:** `slurm` its `[slurm.overseer]` keys and this behaviour, `watching` the state `waiting`.
