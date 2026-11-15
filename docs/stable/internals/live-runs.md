---
id: live-runs
summary: a run as a worker and a client; a plot job; signals and pausing; the run registry, an entry, its state and its stage as values
code: framework/runner/runs.py, framework/runner/cli.py, framework/runner/watch.py, framework/runner/configure.py
---

# Live runs

Runs that wait for another run, and a sweep as such a queue, are on [the run queue](run-queue.md); the listing, a run's name, resuming, running again and changing its points while it runs, on [the runs listing](runs-listing.md).

## Worker and client

A run is configured in the command typed and executed by its worker ([run flow](run-flow.md)): the command plans every configuration and says what refuses it before any worker starts, so a refusal leaves no entry. Accepted, the entry is begun (`configure.commit`, `runs.begin`), so `heimdall runs` lists the run from then, and `configured: <A>/<E>/<R> … · [N] <id>` is said. On a terminal (`cli.live`: a terminal in and out, its foreground, not `--plain`, not a Slurm job, `HEIMDALL_DETACH` not `never`), `heimdall run` then starts the command again with `--worker <id> --configured <id>` (`runs.spawn`: `start_new_session`, stdin from /dev/null, output in `runs/<id>.log`) and follows it as `heimdall watch` does. The worker takes the entry over (`runs.take_over`: its pid, host and log over the entry; when it was accepted stays). It has no terminal, so only signals reach it.

Keys (`watch.Keys`, put back on leaving, at exit, on SIGTERM and Ctrl-Z): `d` leaves it running; `p` sends SIGUSR1; Ctrl-C is sent on to the worker. The client takes the worker's exit code; a worker killed by a signal has its entry finished by the client. `--detach` returns once the worker's pid is in its entry (`cli._begun`); a worker that ends before taking it over has it finished, verdict `its worker never began`, and the command exits 1. A SIGKILLed client leaves the terminal unechoed: `reset` mends it.

In `heimdall watch`: `d` or Ctrl-C leaves; `q` sends one SIGINT; `p` sends SIGUSR1; the last two are refused for another PID namespace's pid. `heimdall stop` signals from the command line and waits until the pid ends. `watch.follow` drops an escape sequence whole, so an arrow key is no letter.

**A plot job.** `heimdall plot` on a terminal, or with `--detach`, is a job too (not with a pipe, `--plain`, `HEIMDALL_DETACH=never`, `--plan` or `--style-sync`). It is configured in the command (`cli.plot_configured`: each document loaded, its `[plot]`, figures and texts checked, its drawing lock tried), its entry begun with `kind = "plot"`, `stage = "plotting"` and `config` its `<A>/<E>/<R>`, then its worker draws, its log one block a stage. On a terminal it is followed (`d: leave it drawing · Ctrl-C: stop it`); `--detach` says `drawing in the background: …`. It ends `done`, `failed` or `stopped`: a stop ends Paint at once, not after its batch, and the log names the sets whose folders were cleared and not finished, with the command that draws them. It has nothing to pause: `p` and `--resume` say so and name `heimdall runs --again <id>`, which draws it again whole; `--jobs` says `a drawing has no points`. An older checkout lists a plot job's entry as a run under its config, and its `--again` refuses it.

## Stopping and pausing

| Signal | First | Second | Third |
|---|---|---|---|
| SIGINT, SIGTERM, SIGHUP | tools get SIGINT, then SIGTERM after 2 s, SIGKILL after 5 s more; exit 6; rerunning resumes | hard stop: SIGKILL at once, still recorded | default: dies with no bookkeeping |
| SIGUSR1 (`p`) | pause: nothing more begins, running points end, exit 6 with `state = "paused"` | force pause: running points stopped as by a hard stop, still paused | |

`Stopper.halted` is read wherever a dispatch would begin: `run_points`, a point lock's wait, combine's groups, `run_one` before each stage, a sweep's runs. A SIGINT after a pause is a stop; after a force pause it does not kill the process, the next does. After a stop, SIGUSR1 does nothing. A run started with SIGHUP ignored (`nohup`) keeps ignoring it, and `cli.catch_signals` leaves that handler alone. While planning, Ctrl-C ends with exit 6, no traceback.

## The registry

`runs.py`, `<Himinbjorg>/runs/<id>.json`: an entry per run and cluster submission, written whole by one writer: at start and end of each run, progress at most every 2 s (`Recorder.EVERY`). Never under a read-only root. Read only when its file's name has an id's shape and the entry is yours; a path it names is never deleted (V191). Kept 30 days, with its log and the control and queue asks beside it (`runs.prune`).

**An entry is a value.** `runs.entry()` and `runs.entries()` return a `runs.RunEntry`, parsed once from the file: typed fields for every key a run writes (`records`, `parallelism`, `point_cores`, `points_failed`, `counts`, what became of a pause: `resumed_by`, `forgotten`), its queue keys as `entry.queue`, and `extra` for any key this version does not know. `entry.as_dict()` gives back what was read, key for key. Readers (the state, `alive`, `queue_of`, `paused`, `again`, the listing, the actions of `heimdall runs`) take a `RunEntry`; writers (`runs.update`, `finish`, the `Recorder`) write dicts, a field at a time.

**Versions.** `runs.VERSION` is 2, written by `begin` as `v`; an entry with `v` 1 or none reads and acts as before. A newer one (`RunEntry.newer`) is listed with ` (newer Heimdall)` after its state and never acted on: `stop`, `--resume`, `--again`, `--dispatch`, `--forget`, `--resume-queue`, `--jobs` and the keys of `runs -i` refuse it (`cli.refuse_newer`), since an old reader must not act on a meaning it does not know.

**State is a value too.** `runs.state_of(entry, live)` returns a `runs.RunState`: logic reads its `word`, one of `runs.STATES`, and the screen prints its `text` (`done, resumed`, `lost, resumed`, `plotting (not reachable from here)`, `exit 3`, `on <host>`), so rewording a text changes nothing a program does. A run whose process is alive is `live`, a word never shown: the screen shows its stage, one of `runs.STAGES` (`running` at its points, `plotting` drawing or measuring, `reporting` building its report; `house.shown_word` gives the one word for colour and `--state`). The stage and the latest step (`name`, `done`, `total`, `phase`) are the entry's `stage` and `step`, written by the run's `Recorder` from the stage's step events ([events](events.md)) at a step's start and end and at most every 2 s between, both None once the stage ends. An entry with no `stage` is `running`, so an older checkout's entry reads as before; a live socket with no entry is `running (unrecorded)`. The word comes from the entry's fields: its `state`, else the first part of its `verdict` when that is a state word, else the verdict its exit code has, else `exit`. A verdict of free text (`the runner failed: …`) gets the word its code gives (`not run`, `exit`) and prints as written; a finished entry with no verdict, no state and an unlisted code is `ended`. `lost` is a process gone with no verdict (no such pid, another start time, another boot); `unknown`, one on another host or in another PID namespace, which this process cannot tell. `RunState` also holds `shown`, `detail`, `resumed`, `forgotten`, `reachable` and `ended`. `heimdall runs --state` takes the words and the stages (`live` all three stages; `forgotten` is a queued run that left its queue unrun; a paused run that was forgotten is `paused`). A pid's start time (`runs.started_at`, how a reused pid is told from the run's own) is `/proc/<pid>/stat`'s on Linux and where that cannot be read `ps -o lstart=`'s text, or `""`.

**Progress:** `cli._runs` plans every run first and hands the `Recorder` each one's point count. A point ended counts once per run key; stage events carry their stage and are not points. An entry finishes with `counts`, `points_completed`, `points_total`, `active_parallel_points`, `configuration_serials`, `configuration_tags`.
