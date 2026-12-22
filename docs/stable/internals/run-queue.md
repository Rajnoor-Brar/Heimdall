---
id: run-queue
summary: a run queued to another waits in its queue, last or first; a sweep of runs is such a queue; dispatch, cancel, prioritise, hold, and a queue lost to a reboot
code: framework/core/cli/INVENTORY.toml, framework/core/watcher/runs.py, framework/core/cli/runs.py, framework/core/cli/run.py, framework/core/execution/initiator.py
---

# The run queue

`heimdall run CONFIG [cfg] --queued-to JOB` configures the run now ([run flow](run-flow.md): a refusal starts nothing), writes its Run's `config/` and its entry as queued, and starts it detached as a worker that waits its turn (`session_queue.queue_run`, then `jobqueue.wait_turn` in the worker). `JOB` is `N`, `pid:N` or `id:<tail>` ([the runs listing](runs-listing.md)).

The job goes **last in JOB's queue**: behind the queue's last live run (running, queued, held or paused; `jobqueue.last_of`), not behind JOB itself, so queuing B and then C to A runs A, B, C.

With `--priority` it goes **first**: next after the queue's head (`jobqueue.first_of`), and each run that waited directly for the head is asked to wait behind the new job (for a sweep, behind its last run); a queue with no live head is refused, and `--priority` without `--queued-to` too.

The last run is read and the new entry written under `runs.queue_lock()`, an exclusive `flock` on `<runs folder>/.queue.lock`, so two jobs queued at once never wait for the same run. At its turn the worker executes what was queued, not today's `configs/`.

The queue's words: a queue has a **head** (running) and **places**; a job is **queued**, **held** or **cancelled**; a waiting job is **behind** another (`queued · behind [1] …7f3a`, `queued behind <id>` in its log).

**In a file.** `[heimdall.run] queued_to = N` (any form; `false` for none) is `--queued-to N` given by the file, the one target a file may set (V302), and `priority = true` beside it is `--priority`. A `[heimdall]` key is its option's name in snake_case: `queued-to` is refused with `did you mean 'queued_to'?`. A typed `--queued-to` wins, and `-D heimdall.run.queued_to=false` runs it now.

A key that names no live run is refused, with that hint. It is read once, by the command typed: a worker never takes it from its file. `--plan`, `--why`, `--show-config` and `--stages plot` pass over it with one line (V304); `heimdall utils check`, `status` and `cluster` never read it.

It is refused after a run that has ended (not paused) or is lost (it would start at once: run it so), after a cluster submission, and with `--plan`, `--why`, `--show-config` or `--stages plot`.

A relaunch adds `-D heimdall.run.queued_to=false`, so `--resume` and `--again` never queue from the file; `--resume JOB --queued-to JOB2 [--priority]` and `--again … --queued-to …` relaunch into JOB2's queue, JOB2 resolved by the command typed to its id (V482). A JOB2 of the relaunched run's own chain is refused, as it would wait for itself.

## The entry

A queued run's entry has `queued_to` (the run it waits behind), `queue` (the queue's id: its head's), `queued` (true while it waits), `held` and, at its turn, `began` (the time it left the queue; `started` stays the time it was queued). The state words are `queued` and `held`; a waiter whose process died is `lost`, as any run. Both are live: in the live list with an `[N]`, blue and yellow. In `heimdall runs` a queued run's place is on its first line, before the config (`[2] host | work | queue …7f3a 2 of 4 | P/a`; `runs.queue_of`), then `pid P : heimdall runs --dispatch N · heimdall runs --cancel N` and its log.

## Waiting

The worker reads the entry it waits behind every `runs.QUEUE_POLL` seconds (5) and says each step in its log (`HH:MM:SS  queue: …`). What it does follows that run's state word (`runs.GIVES_TURN`; the word, not its text):

| The run before | The waiter |
|---|---|
| done, failed, stopped, not run, lost, cancelled, any other end | starts |
| paused | waits; a resume (`resumed_by`) is followed to the new run |
| paused and forgotten | is held, until `--dispatch` |
| cancelled while queued (`left_queue`) | waits behind the run that one waited behind, or starts when it was the head |
| its `queue` changed (a dispatch above) | takes the new `queue` |

A waiter also takes asks another process writes to its ask file (`runs/<id>.queue.json`), each written by `jobqueue.ask` under the queue lock (`runs.ask_queue` is the file's writer below it): `dispatch` (start now), `cancel` (end unrun), `hold` (wait, whatever the run before does, until `--dispatch` or `--cancel`) and `behind` (`{"ask": "behind", "to": ID}`: write `queued_to`, `queue` and `held = false` to its own entry, say `now behind ID`, and go on waiting).

It removes an ask once used (`runs.used_up`, unless a newer one replaced it), so each entry keeps its one writer. An ask never replaces one not yet applied (`jobqueue.refuse_pending`): the new one is refused, naming the run and its pending ask, with the hint to try again in 5 s (`runs.QUEUE_POLL`), and the ask file is left as it was. A SIGINT on a waiting worker cancels it, as `--cancel` does.

A job named by a run's id is that run's latest attempt ([runs listing](runs-listing.md#resuming-and-running-again)). At its turn the run plans and runs as any detached run; when it ends its log says what it lets start.

## Dispatch, cancel, prioritise, hold

- `heimdall runs --dispatch JOB` (`d` at `runs -i`) asks a queued or held run to start now. It keeps its `queued_to` as `dispatched_from` and heads a queue of its own (`queue` is its id), and the runs after it follow it there.
- `heimdall runs --cancel JOB` (`c`) ends a queued or held run unrun (verdict `cancelled`, `left_queue`), and the run after it waits behind the run before it. `--cancel` refuses any other job (a running one: `heimdall runs -s`); `runs --forget` is for a pause only, and on a queued or held job is refused with the hint `heimdall runs --cancel JOB`. Entries that ended `forgotten` are read as before.
- `heimdall runs --prioritise JOB` (`p`) moves a queued or held run next after its queue's head (`jobqueue.prioritise`), under the queue lock, by `behind` asks: it behind the head, the runs that waited for the head behind it, and the runs that waited for it behind its old predecessor. It prints the queue's order once the waiters apply them (within `runs.QUEUE_POLL`). It refuses a run not queued or held, the head, the run already next, and a queue with an ask not yet applied.
- A run that ended `stopped` gives its turn, as a failed one does: the next in its queue starts. `heimdall runs -s --hold` holds them instead: before the SIGINT it writes a `hold` ask to each run queued directly behind the stopped one (`jobqueue.followers_of`, `ask`); a follower with an ask pending refuses it, and nothing is signalled. `run --queued-to … --priority`, a sweep's too, checks every waiter it would move behind before it configures anything, so a refusal leaves no Run and no entry. `stop` on a queued or held job is refused, with the hint `heimdall runs --cancel JOB`. `watch` on a queued run is refused until its turn.

## The grand queue

`heimdall run CFG --queue` joins one queue of K slots (`runs.GRAND`; `runs/grand.json`, 1 unless set): a detached worker waits in `jobqueue.wait_slot`, its entry `queue: grand, queued, joined`. Each poll, under the queue lock, it takes its turn when fewer of the queue's members run than its slots and it is the first waiter by `joined` not held; taking the lock for both the count and the write keeps two waiters off one slot. Its asks are `dispatch` (it starts outside the slots), `cancel`, `hold`, `first` (`--prioritise`) and `behind`. A sweep with `--queue` is one chain: its head a member, the rest behind it, outside the count.

- `heimdall runs --queue-slots K` sets the slots: raising starts waiters within a poll, lowering stops none.
- `heimdall runs --merge Q1 Q2` (a job of a queue, or `grand`) moves Q1's waiting runs, in order, after Q2's last: `behind` asks into a run's queue, `join` asks into the grand queue. Its running head stays; one queue twice, nothing waiting or an ask pending is refused.
- The current list's heading adds `grand queue: R running of K slot(s), W waiting`, and a member shows `queue grand k of n`. `--resume-queue` relaunches a lost member with `--queue`, its `joined` kept. `--again` drops `--queue`.
- `--queue` beside `--queued-to`, `--priority` or a look is refused. It is a mode of one run, never a `[heimdall]` preference.

## A queue lost to a reboot

After a reboot every waiter reads `lost`, and the next run would start with nothing before it.

`heimdall runs --resume-queue RUN` (`cli_runs.resume_queue`; `RUN` names any run of the queue) walks the queue in order and relaunches each `lost` run not relaunched before, detached, as `--resume` does (`relaunch_entry`): the lost entry gets `resumed_by` and reads `lost, resumed`, and a waiter after it waits for the new run.

Each is relaunched from its Run's `config/` (`cli_runs._snapshotted`), begun to execute or not, so an edit made while it waited does not reach it (V334); only a run with no `config/` recorded runs its own argv against today's `configs/`, said `(no config/ recorded: …)`. A relaunch queued to another run takes the id it is handed (`$HEIMDALL_RUN_ID`), so the lost run's `resumed_by` names it.

Each relaunched run is queued to the nearest earlier run that is live after the command (a relaunched one, or an original running, queued or held), or starts at once. Done, failed, stopped, paused, cancelled and forgotten runs are left alone and listed. A queue with no lost run, a cluster submission and an entry from a newer Heimdall are refused, and the command stops at the first relaunch that fails.

`--queued-to` on a run already queued is not built.

## A sweep is a queue

A sweep of runs (`[errand].sweep_runs`) with `--detach`, or followed on a terminal, is a queue (`session_queue.queue_sweep`): every configuration is checked first (a config error anywhere starts nothing; `--points` is refused as for any sweep), then each configured and accepted, its entry queued to the one before, then one worker a configuration (a hidden `--sweep-member KEY`), the first running and each next queued to the one before, each its own run, entry, `[N]` and log.

`--queued-to` with a sweep queues its first to that run. A worker whose entry has not begun within `runs.BEGIN_WAIT` seconds, here or in `--queued-to`, is ended (a queued one is asked to cancel, then sent SIGTERM if still there), and its log's tail is said; a sweep then cancels the runs queued before it, and its first run, already going, runs on.

Followed, the terminal follows each run in turn (`session_queue.follow_worker`): `d` leaves them all going, and a run stopped holds the rest, the terminal saying how to dispatch the next. Without a terminal (`--plain`, a worker, a pipe, cron, a Slurm job, `HEIMDALL_DETACH=never`) the sweep runs its configurations in its own process, one after another: one job and one entry (`heimdall run --help` says so).

A sweep is not pipelined: the runs do not overlap, share no cores budget, view or watch socket, and each is followed alone.

## Why this way

A queued run is its own waiting worker, not started by the run before it, so one that crashes or is killed and never finishes still lets it start (`lost`). The waiter asks nothing of that run's process, so the registry keeps one writer per entry. A waiter costs a sleeping process. Steps are said in the run's log, not in its job's account, whose launch does not exist until its turn.
