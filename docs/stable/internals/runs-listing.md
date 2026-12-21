---
id: runs-listing
summary: heimdall runs: the current list and the history lists, a run's block, its colours and its end; a run's name by its form; resuming, running again, changing its points while it runs
code: framework/core/cli/rec.py, framework/core/offices/configs.py, framework/core/cli/commands.py, framework/core/watcher/runs.py, framework/core/cli/runs.py
---

# The runs listing

A run as a worker and its entry are on [live runs](live-runs.md); a queue, on [the run queue](run-queue.md).

## A run's name

One token names a run, read by its form before anything live is read (`session_jobs.run_ref`, returning the entry, its state and its live number or None; the forms are written once, `session_jobs.JOB_FORMS`). Digits are the current list's `[N]`; digits past it are refused, `no run [N] in the current list: it holds M`, with the hint `id:<digits> is the run <id>` when one id ends in them.

`pid:N` or `p:N` is the live run of that worker (a paused run, having no worker, is refused with its `[N]`). `id:<t>`, or any text holding a letter or a dash, is the run whose id is `<t>` or ends in it; two such runs are refused, up to five listed. Anything else is refused with `a run is N, pid:N or id:<tail>`.

Every option that takes a run takes every form (`JOB` in help, the argparse type `cli_parse.job_ref`): `heimdall run --queued-to`, and `heimdall runs` with each action a flag on a JOB: `-w/--watch [JOB]` (none: the latest live job), `-s/--stop [JOB]` (none: your only running job in this work dir; `--hold`, `--no-wait`), `--cancel`, `--forget`, `--dispatch`, `--prioritise`, `--resume`, `--again`, `--resume-queue`, `-i`, and `--jobs JOB M`.

The `watch` and `stop` commands are gone, refused naming `runs -w [JOB]` and `runs -s [JOB]` (`groups.GONE`); the flags call `cli_runs.watch_named` and `stop_named`. Watching or stopping a JOB asks the watch sockets once (`cli_runs.job_at`).

What cannot be reached is refused by one function, `session_jobs.refuse_unreachable`: a cluster submission, a newer Heimdall's entry (when the job is changed), a worker of another PID namespace (when it is signalled). TAB offers the live numbers, `id:` and `pid:`, then what is behind them.

## The current list and its block

`house_status.live_entries`: jobs still going (live, queued, held) and pauses neither resumed nor forgotten, ordered by when they began (a resumed run by its chain's first start), so its `[N]` stays put while runs end. `heimdall runs` with no option shows it, headed `current`, and numbers it; every option that takes `N` takes the Nth of the same list, made again per command (`session_jobs.live_at`).

A history list (`--5` … `--50`, `--week`, `--month`) names each run by its id, with its `[N]` too when it is current, and is ordered by its runs' ends, the latest last (a run still going ends now): `--5` keeps the five that ended last, `--week` the runs that ended within it (V265). A finished plot job is in no history list unless `--plots`.

`heimdall runs` with no option lists what ended in the last 8 hours (`house_status.RECENT_HOURS`) first, each by its id, then the current list, nearest the prompt (V489); a pause still current and a run still going are not repeated, and an empty window prints nothing. `heimdall runs JOB` is `heimdall runs -i JOB`; beside a history limit or an action it is refused. In `runs -i`, `p` is pause for a running job and prioritise for a queued one.

`house_status.runs_listing` writes a block a run: the index, host, the work dir's title and the config (cut to `house_status.CONFIG_WIDTH` characters, its end kept); its time line, `MM-DD HH:MM · <span> · <state> HH:MM`: the start, how long it ran, how and when it ended (the entry's `finished`; `MM-DD HH:MM` when on another day), none for a run still going; a lost run never wrote an end, so its end is its last sign of life (`house_status.ended_at`: its log's last write, else its entry file's, else its start), marked `~` and never written into the entry (V266); the records, each `<A>/<E>` under `records/` with its Runs (a library entry counted: `<A>/library · N entries`), kept by the entry as the run goes, else read from the config snapshot's folder; the state line (the state or the stage, and at a stage other than `running` its step: `plotting · stats 12/120`, `reporting · report pass 1 of 2`; the points ongoing, the points ended of those planned, `NULL` where an entry did not record it, `(1 failed)` while it runs and its counts when it ended); a queued run's place, `queue …tail k of n`, is on its first line, before the config, so a narrow terminal cuts the config first; the commands that fit it (`--resume N · --forget N` for a pause, `--again <id>` for a failed, stopped or lost run, `--dispatch N · --cancel N` for a queued one, `heimdall runs -w pid:P · heimdall runs -s pid:P` for a running one); and its log.

Each state and stage has its colour (`house_status.STATE_STYLE`; `running` bright cyan, `plotting` and `reporting` cyan, `done` green, `failed` red, `stopped` magenta), as have the state line's counts (`house_status.COUNT_STYLE`), a zero left plain.

Colour only on a terminal, without `--plain`, `NO_COLOR` or `TERM=dumb` (`house_status.wants_colour`), as plain SGR codes (`house_render.paint`, not a library: `[N]` is markup to one and a path may hold brackets); the log is an OSC 8 link to `file://<the entry's host>/…` (`house_status.link`). Without colour the words are the same.

A history list (`--N`, `--week`, `--month`) and `-i JOB` show a run once, its latest attempt's block, with a line after the time line, `attempts: 1 paused 11-03 18:00 · 2 stopped 11-04 02:10 · 3 done 11-04 06:12` (each attempt's state in its colour and its end, `~` before a lost one's guess); a chain of one has none, and `--5` counts runs.

`--json` gives `chain`, `attempt` and `attempts` (`{id, state, started, ended}` each).

`heimdall runs -i JOB` shows a run's block and, on a terminal, the keys of its state, from one table (`cli_runs.VERBS`, `offered`): `w` watch, `s` stop, `j` set jobs for a running one (a drawing: no `j`); `c` cancel, `d` dispatch, `p` prioritise for a queued or held one; `r` resume, `f` forget for a paused one; `a` run again for a failed, stopped or lost one; `q`, always. The keys that change something ask for their word typed, and anything else leaves. Each key calls its command's function itself. Off a terminal the block is printed alone. Each action is a flag too, which acts without the prompt.

## Resuming and running again

`--resume RUN` (`cli_runs.resume_run`) and `--again RUN` (`cli_runs.again_run`) share `cli_runs.relaunch_entry`: the entry's own command (`runs.again`: its `argv` without `--worker`, `--configured`, `--queued-to` and `--detach`, a `--rerun` becoming `--rerun-since <start>`, then `--detach`), by the entry's checkout, from its work dir, through `runs.relaunch`, over the config snapshot of the entry's latest record (`resume_snapshot`: its `config/snapshot.toml` and errand file, never the live `configs/`; a missing or unreadable one refuses, with the command to run by hand, V235).

The new id is chosen first and handed over as `$HEIMDALL_RUN_ID`, beside `$HEIMDALL_CHAIN = "<chain> <attempt>"`: a run is a chain of attempts, its id its first attempt's (V447), and the relaunch is one attempt more (`runs.given_id`; a malformed value starts a chain of its own).

`runs.chain_of` gives a chain's attempts in order, `runs.chain_id` its id; an old entry with no `chain` is chained by its `resumed_by` links, both ways, and an old `--again`, which wrote none, is a chain of its own. `runs/` is never rewritten.

`id:<t>` naming a run's id names its latest attempt, any other attempt's id that attempt (`session_jobs.run_ref`), so `--again`, `--forget` and `--cancel` by a run's id act on what it is now. A file that sets `[heimdall.run] queued_to` itself gets `-D heimdall.run.queued_to=false` on its relaunch, so it starts without waiting; imports are not read (V303).

A resume marks the paused entry `resumed_by` first (its worker clears it again if it never runs), so the entry leaves the live list; `--again` leaves the old entry as it is and is refused, with the state, for a run that goes, is paused or is a cluster submission. `--forget` (a pause only) writes `forgotten`; nothing is deleted.

A resumed `--rerun` keeps a cut-off (`--rerun-since`, `record.stale`), so what the paused job ran itself is not run again.

## Points at once, while it runs

`heimdall runs --jobs JOB M` (or `j` at the prompt) changes a running job's points at once. It writes `runs/<id>.control.json` (`runs.write_control`: `parallelism`, `by`, `at`, whole and atomically) and sends the worker SIGUSR2, only to a job of this user in this PID namespace; a paused, ended or cluster run is refused.

`M` is 1 to `Stopper.CEILING` (256); a note says so when `M` times the costliest point's cores (`point_cores`) exceeds the machine's. The worker catches SIGUSR2 beside SIGUSR1 (`session_signals.catch_control`; a spawned worker ignores it until then).

The handler only sets `Stopper.control`; a daemon thread (`session_signals.control_thread`, `apply_control`) reads the file and calls `Stopper.set_parallelism`, writes the entry's `parallelism` and a `parallelism` event, which the job's account keeps and the views say. A missing or bad file, or an `M` over the ceiling, is ignored with a note in the log.

The cap is `Stopper.cap(configuration.parallelism)`: the live number once given (for later configurations of a sweep in one process too; each run of a queued sweep takes its own), else the configuration's; `execute.run_points` reads it at every dispatch, and there is no serial branch: a run at 1 is a pool of one, made for the ceiling with its threads made as points start.

Raising starts more points within half a second; lowering starts none until fewer than `M` run, and stops none. Parallelism is in no identity.

## Cleaning the registry

`heimdall runs --clean [--older DAYS | --all] [--state S,…] [--keep-logs] [--plan] [--yes]` (`cli_runs.clean_runs`, `house_clean.clean_selection`) removes this user's whole chains whose every attempt is over, whose last end is older than the edge (1 day unless given), and whose latest attempt is in `--state` when given. A chain a going entry names (`queued_to`, `queue`, `dispatched_from`) is kept, and listed with why.

Each chain is listed with its id, state, end and the `--again` it ends; then it asks for the word `clean`, unless `--yes`. One remover (`runs.remove_entry`) serves it and `prune`: the entry, its log (not with `--keep-logs`), its control and asks, never `records/`. Whole chains only, so a later attempt's `--again` never breaks (V485).
