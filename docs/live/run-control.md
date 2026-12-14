---
id: live-run-control
summary: a run's control (design 29, round 60): the worker as its run's manager, its phases as processes, asks down and their signals, a Slurm stop clean first
affects: run-flow, live-runs, watching, slurm
issue: none
code: framework/runner/run_phases.py, framework/runner/session.py, framework/runner/launch.py, framework/runner/stopping.py, framework/runner/session_signals.py, framework/runner/cluster.py, framework/runner/job_state.py
---

# A run's control (live)

## Now holds

- **Phase order by a lock:** a launch's `points.lock`, held shared by each points job from its start; a job with a finish stage (combine, post, stats, plot, report) that applies takes it exclusive before the first, waiting and saying once "finish: waiting for this launch's points jobs to end (points.lock)"; a stop ends the wait. One process running points and finish lets its share go first. A dead job's share is the kernel's to free, so a finish never overlaps a live points job, whoever starts it (design 29 P4.1).
- **Asks come down:** `heimdall runs -s`, `--pause`, `--jobs` (and `s`, `p` in a watch) on a local run write the ask to its launch, the one whose `expected` names its registry id: `launch.json`'s `asks` holds `stop` and `pause` with a `count` (and when, by whom) and `jobs` with `count`, `force` and when; one job's own, `jobs/<id>/ask.json`. Then the process is signalled as before, the bell that rings at once. Each job heeds the run's asks and its own at each heartbeat, as their signals would be (a first stop clean, a second hard; a first pause a pause, a second a force pause; a stop stays a stop; a cap), each once, saying "asked: stop 1 (heimdall runs)". So a job with no signal (another process, another node) stops within a heartbeat (design 29 P5.1).
- **A worker is its run's manager** (`run_phases`, design 29 P4.2): a detached, queued or followed run of one configuration (`heimdall run … --worker ID`) plans and refuses, begins its launch (`launch.json` `entry` = its id), then runs each phase as a child process of its own, in order: pre (the next only when it succeeded), points, finish (`combine,post,stats,plot,report`, whatever the points did); a halt (exit 6), a refusal or a death ends the chain, and the run's exit is the last child's. A child is the worker's command again with `--stages` its phase's and `HEIMDALL_PHASE`, in a session of its own, writing the worker's log; its job is `<phase>-<ID>` (`jobs/pre-ID/`, `points-ID/`, `finish-ID/`), each with its `state.json`, account and locks. Its events are relayed to the manager (a pipe, `HEIMDALL_RELAY`), so the registry, `heimdall runs -w` (the socket), the keys and `--journal` hear one run: one `run started`, one `run finished`, one verdict. A child begins where the one before it left (`jobs/<id>/carry.json`: its verdict, counts, failures) and knows the run's whole stages, so the verdict, a pause's "not run: …" and the exit code are those of one process. The manager passes SIGINT, SIGTERM, SIGHUP, SIGUSR1 and SIGUSR2 to the running child; a stop or a pause between phases is written as an ask, which the next child heeds at its start. A worker of several configurations still runs in one process.
- **An ask and its bell are one:** a job counts the stops and pauses it applied, by a signal or an ask (`Stopper.heard`); a signal whose ask it heeded first, or an ask whose signal came first, is not counted again, so a first `runs -s` (its ask, then SIGINT) is a clean stop, never a hard one at the next heartbeat. A signal with no ask (Ctrl-C, Slurm's USR1) counts as ever.
- **A Slurm stop asks first:** `heimdall runs -s` on a submission with a `launch.json` writes the run's stop ask and says what it stops (its running jobs, their running points, ended cleanly within a heartbeat, partial outputs kept; a job not yet started begins nothing, as each job heeds its asks as it starts). A second `-s`, or `runs -s … --force`, `scancel`s its jobs at once and marks the entry cancelled; an older submission is `scancel`led at once as before (design 29 P5.2).

## Stable pages need

- run-flow: a worker as its run's manager; its phases as children (`<phase>-<id>`), relayed, carried; `points.lock` orders the phases.
- live-runs: asks in `launch.json` and `ask.json`, a signal their bell, counted once; what a manager passes on.
- slurm: `runs -s` on a launch asks first; a second or `--force` `scancel`s.
