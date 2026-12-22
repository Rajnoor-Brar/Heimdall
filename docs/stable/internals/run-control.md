---
id: run-control
summary: a run's control: a worker manages its phases as child processes, relayed and carried; points.lock orders them; a lost run resumed; asks down; a Slurm stop clean first
code: framework/core/execution/worker.py, framework/core/execution/point.py, framework/core/execution/initiator.py, framework/core/execution/overseer.py, framework/core/execution/settings.py, framework/core/execution/asks.py, framework/core/execution/foreman.py, framework/core/execution/workdb.py, framework/core/watcher/view.py, framework/core/execution/sizing.py, framework/core/execution/slurm.py
---

# A run's control

What a run's tree is and what each node writes: [run-tree](run-tree.md). This page is how a run is driven: its phases, their order, a resume, and the asks that come down. Design 29, round 60.

## A worker is its run's manager

A detached, queued or followed run of one configuration (`heimdall run … --worker ID`) is its run's manager (`run_phases.manage`). It plans and refuses as any run does, begins its launch (`launch.json` `entry` = its id), then runs each phase as a child process, in order:
1. **pre**, when the run has pre tools; the next phase only when it succeeded;
2. **points**;
3. **finish** (`combine,post,stats,plot,report`), whatever the points did.

A halt (exit 6), a refusal, a death, or a non-zero exit with no carry written (an error, a crash) ends the chain, as it would end one process. The run's exit is the last child's.

A child is the worker's own command again, with `--stages` its phase's and `HEIMDALL_PHASE` (its phase, job, the run's whole stages, whether it is the last, the carry before it), in a session of its own, writing the worker's log. Its job is `<phase>-<ID>` (`jobs/pre-ID/`, `points-ID/`, `finish-ID/`), each with its own `state.json`, account and locks. A child has no registry entry, socket, view or journal of its own: those are its manager's.

- **The relay:** a child writes every event of its bus to a pipe (`HEIMDALL_RELAY`), and the manager hands each to its own bus as it came (`Bus.forward`). So the registry's recorder, `heimdall runs -w` (the socket), the keys and `--journal` hear one run: the first child's `run started` and the last child's `run finished` alone. A `--jobs` change a child applies reaches the recorder through it, its "was" the manager's.
- **The carry:** a child ends by writing `jobs/<id>/carry.json` (its verdict, the points done, failed and lost, the failures), and the next begins from it. Each child knows the run's whole stages, so the verdict, a pause's "not run: …" and the exit code are those of one process; the child that ends the chain says the verdict, the others say nothing at their end.
- **Signals:** the manager passes SIGINT, SIGTERM, SIGHUP, SIGUSR1 and SIGUSR2 to the running child, whose handlers are a run's own (the stop ladder, the pause, `--jobs`). A stop or a pause heard between two phases is written as an ask, which the next child heeds as it starts.

A worker of several configurations still runs them in one process, and a run typed in the terminal is not managed.

## Phase order by a lock

A launch's `points.lock` (`launch.PhaseLock`) is held shared by each points job from its start. A job with a finish stage that applies takes it exclusive before the first, waiting and saying once "finish: waiting for this launch's points jobs to end (points.lock)"; a stop ends the wait. One process running both lets its share go first. A dead job's share is the kernel's to free, so a finish never overlaps a live points job, whoever starts it: a manager's child, a Slurm finish job, or a `--stages stats` run joined to the launch.

## A lost run resumes its launch

`heimdall runs --resume JOB` of a lost run (its manager died) whose launch has a phase not seen through relaunches its command in the same launch (`HEIMDALL_LAUNCH`, `run_phases.resumable`). Seen through means ended with its carry written, not paused, stopped or a failed pre. The new manager becomes the launch's `entry`, then:
- skips each phase whose job saw it through;
- waits for one whose job still runs (the dead manager's child goes on in its own session), saying once "resume: waiting for points-<id> …";
- runs again one that died, and begins the next from the last one's carry.

No point runs twice, and the verdict is one process's. A paused run resumes as before: its command again, in a new launch.

## Asks come down

`heimdall runs -s`, `--pause` and `--jobs` (and `s`, `p` in a watch) on a local run write the ask to its launch (`launch.ask`), then signal its process as before, the bell that rings at once (`launch.ring`):
- the run's asks are `launch.json`'s `asks`: `stop` and `pause` with a `count` (and when, by whom), `jobs` with `count`, `force` and when;
- one job's own are its `jobs/<id>/ask.json`.

Each job heeds the run's asks and its own as it starts and at each heartbeat, as their signals would be (`Stopper.heed`): a first stop clean, a second hard; a first pause a pause, a second a force pause; a stop stays a stop; a cap. Each is heeded once and said, "asked: stop 1 (heimdall runs)". So a job with no signal (another process, another node) stops within a heartbeat.

**An ask and its bell are one:** a job counts the stops and pauses it applied, by a signal or an ask (`Stopper.heard`). A signal whose ask it heeded first, or an ask whose signal came first, is not counted again, so a first `runs -s` is a clean stop, never a hard one at the next heartbeat. A signal with no ask (Ctrl-C, Slurm's USR1) counts as ever.

## A Slurm stop asks first

`heimdall runs -s` on a submission with a `launch.json` writes the run's stop ask and says what it stops: its running jobs and their running points, ended cleanly within a heartbeat, partial outputs kept; a job not yet started begins nothing. A second `-s`, or `runs -s … --force`, `scancel`s its jobs at once and marks the entry cancelled (`cluster.stop`). An older submission is `scancel`led at once, as before.
