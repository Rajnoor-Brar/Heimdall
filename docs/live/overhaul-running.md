---
id: live-overhaul-running
summary: running, watching, stopping and stages after the overhaul: what replaces the worker, its phases, the run queue and the live view
affects: run-queue, live-runs, run-flow, run-control, stages, views, watching, first-run, failures, guide-failures, everyday, sweeps, example-sweep
---

# Running and watching, after the overhaul

A launch has staff now: an **overseer** that hands out tasks, **foremen** that hold workers, **workers** that run one task each. How they work: [overhaul](overhaul.md); the commands' flags: [overhaul-cli](overhaul-cli.md); on Slurm: [overhaul-slurm](overhaul-slurm.md).

## Now holds

**A launch**
- `heimdall run` configures in the command typed, as before: a refusal leaves nothing. Accepted, it writes the Run's `configs/` and `live/work.db` (its tasks), then starts the overseer in a session of its own. The launch never depends on the terminal: closing it, or Ctrl-C, leaves the Run going.
- On a terminal the app opens on the Run. `--detach` returns at once. `--wait` prints plain lines until the end, and exits 0 when the verdict is `done`, else 1. A refusal before anything runs exits 2.
- The stages are tasks of one graph, in the same order (`pre`, `points`, `combine`, `post`, `stats`, `plot`, `report`): a stage's tasks are ready when what they need is done. There are no phases as child processes, no `points.lock`, no carry, no relay.
- A point's own steps (cards, prepare, groups, settle, record, `.complete` last) are as [run-flow](../stable/internals/run-flow.md) says. How many run at once is `[local] workers`, or a Slurm foreman's slots.
- A relaunch is the same command, or `heimdall run <A>/<E>/<R>`: complete points are skipped, and what a dead launch held goes back to the queue. Each launch is numbered (`logs/001/`, `002/`, …), and its account is in `logs/attempts.jsonl`.
- `sweep_runs` is a chain: every configuration is checked first, then each is its own Run. One that fails lets the next start; `runs -s` on a Run waiting its turn ends that one.

**Asking a Run something**, from any terminal, the app (`s`, `p`, `r`, `k`), or a node:

| Ask | Does |
|---|---|
| `heimdall runs -s <AER>` | stop: running tasks end by themselves, none starts; the Run ends `stopped` |
| `-ss`, or `-s --force` | kill: running tasks are cancelled (SIGTERM, then SIGKILL after `[runs] kill_grace`) |
| `-p`, `-r` | pause: no task starts, and the Run stays live until resume |
| `-c <task>` | cancel one running task |
| `--jobs N` | at most N foreman jobs, on Slurm only |

An ask is a file in the Run's `live/asks/`, applied by the overseer within `[runs] state_every`. No signal is part of it, so it works across nodes. An AER may be a unique tail of itself.

**Watching.** `heimdall runs -w [AER]` opens the app's Watch tab, or with `--plain` (or no terminal) prints what changed and a line a minute. Both read the staff's state files; nothing listens on a socket. What the tabs show: [overhaul-app](overhaul-app.md).

**A point that fails**
- The supervisor's rules hold (first nonzero exit blamed, stalls, timeouts, count checks, partial names). After SIGTERM a tool has `[runs] kill_grace` seconds, and a tool the kernel killed for memory fails with cause `oom`.
- Its folder is `records/<R>/points/<point>/`, kept whole. Its tools' logs: `heimdall log <A>/<E>/<R>/<point>[/<tool>]`, or `runs -l <AER> <point>`. A failed tool's last lines are always kept; everything a tool says, with `--log-intensity verbose`.
- A task lost with its worker or node is requeued and costs no try. Past `[runs] requeues` times it fails, cause `requeues`.

## No longer holds

- **The worker as a run's manager**, `--worker`, `--configured`, `--as-configured`, `run_phases`, `HEIMDALL_PHASE`, `HEIMDALL_RELAY`, `HEIMDALL_LAUNCH`, `HEIMDALL_DETACH`.
- **The signals and keys of a followed run:** SIGUSR1 to pause, one, two or three SIGINTs, `d`/`p`/`s` in the view's last row. A paused Run no longer ends (exit 6): it waits.
- **The registry of `runs/<id>.json`**, its `[N]`, `pid:N` and `id:<tail>` names, its state words `live`, `held`, `forgotten`, and the watch socket. `heimdall runs` finds Runs in the work dirs it knows and names them by AER.
- **The run queue:** `--queue`, `--queued-to`, `--priority`, `runs --dispatch|--prioritise|--hold|--merge|--resume-queue|--forget|--again`, and `[heimdall.run] queued_to`. Each is refused, naming why. A direct launch beside another says so and starts.
- **A drawing as a job:** `heimdall plot` and `stats` draw in the command typed; `--detach` is refused. `runs --file` and `run --journal` are gone.
- **`--jobs M --force`**, which shed running points. `[watch] columns` is read by nothing.

## Stable pages need

- `run-queue`, `live-runs`, `run-control`, `views`: rewritten whole, from this page and the overseer's, foreman's and watcher's.
- `run-flow`: its first section (configure, commit, worker), § Points at once, § Several runs and § On a cluster; `configs/` for `config/`. The planning steps, scopes, one point and combine stand.
- `stages`: stages as tasks; § Around the walk but for the plot document's rule.
- `watching`, `first-run`, `everyday`, `sweeps`, `example-sweep`: the table and keys above for jobs, pause, resume, `--again` and the queue; `sweep_runs` as a chain; `parallelism` as `[local] workers`.
- `failures`, `guide-failures`: the grace after SIGTERM, cause `oom`, exit codes of `run` (0, 1 with `--wait`, 2), where the logs are, `--log-intensity verbose` for `--logs`, no `--journal`.
