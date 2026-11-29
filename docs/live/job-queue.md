---
id: live-job-queue
summary: The job queue's rules in runner/jobqueue.py, --queued-to puts a job last, --priority, --prioritise, runs --cancel; one JOB form, runs -w/-s.
affects: run-queue, watching, runs-listing, live-runs, glossary, first-run, run-flow, errand-file
---

# The job queue (live)

## Now holds

- The queue's rules are in `runner/jobqueue.py` (rank 3): `wait_turn` (a queued run's worker waiting its turn), `say` (its word in its log), `queued_fields`, and the asks another process writes to a waiting worker, `ask_dispatch` and `ask_cancel`. The commands that resolve a job and print (`queue_run`, `queue_sweep`, `dispatch_run`, `cancel_run`, `forget_run`) stay in `cli.py`.
- `heimdall run … --queued-to JOB` queues the new job **last in JOB's queue**: behind the queue's last live run (running, queued, held or paused), not behind JOB itself (`jobqueue.last_of`). Queuing B and then C to A runs A, B, C. A sweep of runs queued to JOB has its head there.
- A waiting worker takes a third ask, `behind`: `{"ask": "behind", "to": ID}` in its ask file (`runs.ask_queue(id, "behind", to=ID)`). The worker writes `queued_to` (and `queue`, and `held = false`) to its own entry, says `now behind ID`, removes the ask file (`runs.used_up`, unless a newer ask replaced it) and goes on waiting. The entry keeps its one writer. `runs.queue_asked` returns the ask as written, not only its word.
- `heimdall run … --queued-to JOB --priority` queues the new job **first in JOB's queue**: next after the run at its head (`jobqueue.first_of`), and each run that waited directly for the head is asked to wait `behind` the new job (for a sweep, behind its last run). `--priority` is a preference (`priority = true` in a `[heimdall]` table, beside `queued_to`), passed over on a look; without `--queued-to` it is refused. A queue with no live head is refused too.
- `heimdall runs --prioritise RUN` moves a queued or held run next after its queue's head (`jobqueue.prioritise`), under the queue lock, by behind asks: it behind the head, the runs that waited for the head behind it, and the runs that waited for it behind its old predecessor. It prints the queue's order once the waiters apply them (within `runs.QUEUE_POLL`). It refuses a run not queued or held, the head, the run already next, and a queue with an ask not yet applied.
- `heimdall runs --cancel RUN` ends a queued or held job unrun (round 01 P3.1): it writes the `cancel` ask (the ask word was `forget`), and the waiting worker ends `cancelled` with `left_queue`, so the run after it waits for its predecessor. A SIGINT on a waiting worker does the same: it no longer ends `stopped` holding its followers. `--cancel` refuses any other job (a running one: `heimdall stop`). `runs --forget` is for a pause only: on a queued or held job it is refused with the hint `heimdall runs --cancel JOB`. Old entries that ended `forgotten` are read as before.
- A run that ended `stopped` gives its turn, as a failed one does (round 01 P3.2, `runs.GIVES_TURN`): the next in its queue starts. `heimdall stop --hold` holds them instead: before the SIGINT it writes a `hold` ask to each run queued directly after the stopped one (`jobqueue.followers_of`, `ask_hold`), and a waiter that reads one is `held`, whatever its predecessor does, until `runs --dispatch` (or `--cancel`). A paused run that was forgotten still holds. `stop` on a queued or held job is refused, with the hint `heimdall runs --cancel JOB`.
- `heimdall runs -i JOB`'s keys come from one table, `cli_runs.VERBS` (round 01 P3.3), by the job's row (`prompt_state`): a running job `w` watch, `s` stop, `j` set jobs (a drawing: no `j`); a queued or held one `c` cancel, `d` dispatch, `p` prioritise; a pause `r` resume, `f` forget; a failed, stopped or lost one `a` run again; `q` leaves, always. A key that changes something asks for its word typed. Each key calls its command's function itself (`watch_job`, `stop_job`, `cancel_run`, …), not the command with built arguments. A queued job is no longer offered `s` stop or `f` forget.
- A job is named one way everywhere, `JOB`: `N`, `pid:N` or `id:<tail>` (round 01 P4.1). Every option naming one takes the argparse type `cli_parse.job_ref`, and the forms are written once (`cli.JOB_FORMS`). `heimdall runs` takes each action as a flag on a JOB: `-w/--watch [JOB]` (no JOB: the latest live job; `--file` a file's events instead), `-s/--stop [JOB]` (no JOB: your only running job in this work dir; `--hold`, `--no-wait`), `--cancel`, `--forget`, `--dispatch`, `--prioritise`, `--resume`, `--again`, `--resume-queue`, `-i`, and `--jobs JOB M`. `heimdall watch [JOB]` and `heimdall stop [JOB]` are the aliases of `runs -w` and `runs -s` (P4.2): each calls what its flag calls (`watch_named`, `stop_named`), and its help says which. A config, `--pid` and `-i` on `watch` and `stop` are gone: a config is read as an id's tail, which none ends in. Watching or stopping a JOB asks the watch sockets once (`cli_runs.job_at`, `run_ref(ref, live)`). Every hint names the new forms: `heimdall watch pid:N`, `heimdall stop pid:N`, `heimdall runs --jobs JOB M`. What cannot be reached is refused by one function, `cli.refuse_unreachable` (P4.3), each in one text: a cluster submission, a newer Heimdall's entry (when the job is changed), and a worker of another PID namespace (when it is signalled).
- A queued job's place is on its first line in `heimdall runs`, before the config: `[2] host | work | queue …7f3a 2 of 4 | P/a` (round 01 P5.1). A narrow terminal cuts the config first, and the state line no longer carries the place.
- The queue's words are one set (round 01 P5.2): a queue has a **head** (running) and **places**; a job is **queued**, **held** or **cancelled**; a waiting job is **behind** another (`queued · behind [1] …7f3a`, `queued behind <id>` in its log). No user string says "queued after", "predecessor" or "queued to"; docstrings may.
- A `[heimdall]` or `[heimdall.<command>]` key is written in snake_case, its option's name: `queued_to`, `no_plot` (round 01 P5.3). A dashed key (`queued-to`) is refused with `did you mean 'queued_to'?`, and so is `-D heimdall.run.queued_to=…`. A relaunch adds `-D heimdall.run.queued_to=false`.
- The last run is read, and the new entry written, under `runs.queue_lock()`: an exclusive `flock` on `<runs folder>/.queue.lock`, so two jobs queued at once never wait for the same run.

## No longer holds

- `cli.wait_turn`: it is `jobqueue.wait_turn` (run-queue).
- `--queued-to RUN` waits for RUN itself, so two jobs queued to one run fork its queue (run-queue, runs-listing).

- A queued or held job is forgotten (`runs --forget`), ending `forgotten`; a SIGINT on its waiting worker ends it `stopped` and holds the runs after it (run-queue, live-runs).

- A stopped run holds the runs queued after it until they are dispatched (run-queue, live-runs).

- `heimdall watch CONFIG [CONFIGURATION]`, `watch --pid N`, `watch -i N`, `stop CONFIG`, `stop --pid N`, `stop -i N` and `runs -i N --jobs M` (watching, first-run, run-queue, runs-listing, run-flow).

## Decisions

## Stable pages need

- run-queue: `cli.wait_turn` → `jobqueue.wait_turn`; `--queued-to` puts a job last in its queue, under the queue lock; `--priority` puts it first, next after the head; `runs --prioritise` moves a waiting run there.
- run-queue, live-runs, glossary: `runs --cancel` for a queued or held job, its verdict `cancelled`; `--forget` for a pause only; a SIGINT on a waiting worker cancels it.
- run-queue, live-runs: a stopped job's followers start in turn; `stop --hold` holds them; `stop` refuses a queued job.
- live-runs: `runs -i`'s keys by state, as above (`c` and `p` new; a queued job's `s` and `f` gone).
- runs-listing: a queued job's line offers `runs --cancel`, not `--forget`.
- runs-listing: a queue no longer forks when two jobs are queued to one run.
- glossary: the rows **head**, **place**, **behind**, **held**, **cancel** and **JOB**; run-queue, runs-listing, live-runs: "after X" and "queued after" become "behind X".
- errand-file, run-queue, runs-listing: `[heimdall]` keys in snake_case (`queued_to = 2`, `-D heimdall.run.queued_to=false`); a dashed one is refused.
- runs-listing: the queue's place moves from the state line to the first line, before the config.
- watching, first-run, run-queue, runs-listing, run-flow: `JOB` (`N`, `pid:N`, `id:<tail>`) for `watch` and `stop`; `runs -w`, `runs -s`, `runs --jobs JOB M`; a live job's line offers `heimdall watch pid:P · heimdall stop pid:P`.
