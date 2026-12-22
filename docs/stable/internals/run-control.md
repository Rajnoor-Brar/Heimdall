---
id: run-control
summary: what can be asked of a live Run and how: asks as files, what a stop, a kill and a pause do, who may ask, asking a Run whose overseer waits or is gone
code: framework/core/execution/asks.py, framework/core/cli/runs.py, framework/core/execution/overseer.py
---

# Asking a live Run

An ask is a file: `live/asks/<ms>-<verb>.ask`, written whole and renamed in by `asks.write`. The overseer applies what waits there within `[runs] state_every`, records it in `work.db`, and moves the file to `asks/done/` or `asks/refused/`. No signal is part of it, so an ask works from any terminal, the app, or another node that sees the work dir.

| Verb | From | Does |
|---|---|---|
| `stop` | `runs -s`, `s` | nothing more is handed out; running tasks end by themselves; the Run ends `stopped` |
| `kill` | `runs -ss`, `runs -s --force`, `k` | running tasks are cancelled: SIGTERM, then SIGKILL after `[runs] kill_grace`. On Slurm the command also `scancel`s the Run's jobs, so a dead overseer cannot block it |
| `pause`, `resume` | `runs -p`, `-r`; `p`, `r` | nothing more is handed out, and the Run stays live until it is resumed |
| `cancel` | `runs -c TASK`, `c` | one running task is cancelled |
| `foremen` | `runs --jobs N` | at most N foreman jobs, on Slurm only; `0` lifts it |

- **Refused:** an ask written by another user, one that does not parse, and `foremen` on a direct launch. The refusal and its reason are in `work.db` and the staff's log.
- **A stop loses nothing complete.** A cancelled or stopped point keeps no `.complete`, and `heimdall run <AER>` runs it again.
- **A paused Run holds its place:** on Slurm its jobs keep running, idle, to their time limit. One paused through its overseer's own limit ends `lost`.

## When no overseer hears

- **Its overseer's job waits** (it handed over to the next, [slurm](../guide/slurm.md)): `runs` lists the Run as `waiting`. A stop or a kill then cancels that job and the foremen's, and ends the Run from the command.
- **Queued in a chain** (`sweep_runs`): a stop ends that Run alone, and the chain goes on with the next.
- **Dead:** `runs` says `lost?`: a launch that began, with no staff and no end. There is nothing to stop, and `heimdall run <AER>` goes on from there.

A name may be any unique tail of `<A>/<E>/<R>`; without one, a command that watches takes the newest live Run.
