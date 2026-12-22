---
id: decisions-watching
summary: why a run is shown and followed as it is: views, the event stream, the registry, workers, queues, pausing and stopping
---

# Decisions: watching a run

The full account of each is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

**These are Heimdall 2's.** Its registry, workers that follow a job, queues, event stream and live view went with Heimdall 3; why what replaced them is as it is: [staff](staff.md), [app](app.md). V32, V265 and V399 still hold.

- **V26** One block per finished point in the views. Refined by V156.
- **V32** A view never blocks the run: a terminal that stops reading loses the display, never the supervision.
- **V72** One event stream: every view is a listener, and runtime state stays off disk.
- **V156** What a run shows: a heading with when it ended, errors under the progress, not over it.
- **V181** Signals and the watch socket made fit for detached runs: the Ctrl-C ladder.
- **V182** The run registry: what runs and ran on this machine, in Himinbjorg's `runs/`.
- **V183** A run on a terminal is a worker it follows; `--detach`; `heimdall runs -s`.
- **V184** Cluster submissions are in the registry.
- **V191** The registry reads only your own entries, and never deletes a path an entry names.
- **V221** `heimdall runs` shows running jobs by default.
- **V222** In `watch`, `d` detaches and `q` stops.
- **V230** `p` pauses: running points end, none more starts; a second press discards them.
- **V231** Live runs by index: `runs`, `watch -i N`, `runs --resume N`.
- **V232** Pausing's review defects fixed: a pause while planning says nothing ran.
- **V236** A sweep is a queue: a chain started on each end, each run its own. A failed predecessor lets the next start, a stopped one holds it; a dispatch in the middle splits the queue. Supersedes V75's pipelined sweep.
- **V237** A queued run is its own waiting worker, not started by its predecessor, so a crashed or killed predecessor still lets it start. The registry keeps one writer per entry, at the cost of a sleeping process.
- **V238** A registry entry and its state are values: logic reads the state's word, the screen its text, so rewording changes nothing a program does. A newer entry is listed and never acted on.
- **V239** A free-text verdict gets the word its exit code gives and prints as written; a finished entry with no verdict, state or listed code is `ended`.
- **V240** `heimdall runs` prints a block a run: records' `<A>/<E>`, ongoing jobs, the commands that fit. Colour is plain SGR codes, not rich, as `[N]` is rich markup. `runs -i` takes a live number or an id.
- **V241** `--jobs`: the cap is an override on the Stopper, so a sweep's later configurations take it; the pool is sized to 256; a signal handler only sets an Event; lowering stops no running point.
- **V265** A history list orders runs by their ends, since the question it answers is what finished last. The live list orders by start, since its `[N]` must not move while runs end.
- **V266** A lost run's end is its last sign of life (its log's last write, its entry's, its start), marked `~`. It is never written into the entry, which would make it read as ended rather than lost.
- **V299** One resolver for every option that names a run, `cli.run_ref`, returning (entry, state, its live number or None).
- **V300** A run's name is read by its form alone, never by a number's size or by what is live: digits, `pid:`/`p:`, `id:` or text with a letter or a dash, in that order, and the rest refused with the forms.
- **V301** Digits that name no live run are refused, never taken as an id's tail; the hint names `id:<digits>` when one id ends in them, or how many do, before the live list.
- **V302** `queued-to` is the one target a file may set, and `false` is its "none": a relaunch's "not this time", and the user's.
- **V303** A relaunch says `--set heimdall.run.queued-to=false` only when its file sets the key itself (imports are not read), so a run of an older checkout is never handed a key it would refuse.
- **V304** A look passes over the file's key with one line; a typed `--queued-to` with a look is refused, since the user asked for both.
- **V331** The command configures and accepts; its worker executes. The entry is the command's from acceptance, taken over by the worker (`--configured <id>`), so a run is listed from the moment it is accepted and a refusal leaves no entry.
- **V337** A run executed in its command's process (not a terminal, `--plain`, a cluster job) executes the plans configuration made, with no second plan; only a worker plans again, cheaply, from the Run's `config/`.
- **V347** A stage ends by a step event with no name, said by the reporter's `close`, since the reducer cannot know a stage's last step; one block a stage, not one a step.
- **V348** With a bus, a step's last line goes only into its event (the block keeps it); without one, it is printed: no line is said twice.
- **V349** A step's count heard after its end, or a stage's after its end (a watcher's replay of the socket's latest counts), is passed over.
- **V350** Plotting closes before the report begins: its block is out while pdflatex runs, and a report's failure is the `reporting` block's verdict, not the drawing's.
- **V351** A run's stage reaches its entry by its step events, through the Recorder that already writes the entry, not by a separate `runs.update` in `draw_run`: the Recorder holds the entry in memory and would write an update made around it back over.
- **V352** A stopped drawing ends at once, Paint with it, not after its batch: a batch can be minutes of pages, and what is half drawn is named instead.
- **V393** The live view fits its terminal: the summary line first, the keys last, the points in full while they fit, else stacked without notes or blank lines, the longest-running first, then `… and N more`; under 4 rows for points, none. A run's headings are one width.
- **V394** A late watcher learns what ended from one snapshot the run's process keeps in memory, a record a point; what the hub keeps grows with points, not events. No file (runtime state stays off disk, 2026-10-03).
- **V395** Points that ended before the view began are grids, a group a verdict in the order complete, held, done, failed, stopped, each with its count and hint; points ending while the view is on keep their blocks.
- **V396** A grid's names a row is `machine.toml`'s `[watch] columns` (1 to 12, 5 by default): the terminal's, never a study's file.
- **V397** (superseded by V619) A Run's `run.jsonl` is its last run's; the runs before are in `log/`, `[run] log.runs` of them (5, counting the last). An old file of many runs moves whole: no work dir is rewritten.
- **V398** A run whose points all ended done or skipped is compacted to its start, a line a point with its tools' exits, and its end (`[run] log.compact`, true by default); a failed, stopped or killed run keeps every event.
- **V399** Ctrl-C leaves a followed run running and `s` stops it, in its own view and in `heimdall runs -w`; a run nothing follows still stops on Ctrl-C.
- **V400** A worker's progress line comes every 60 s by default (`worker_every`), as `run.jsonl`'s.
- **V401** A step's count moves with the slow part: the statistics count by bar graph drawn, the summary a phase; `library adopt` and `verify` by point, `clean`'s scan by Run, the pre and post stages by tool.
- **V445** A watch socket counts for the registry its greeting names: abstract sockets have no folder to scope them, and the registry is what a test already scopes (`HEIMDALL_RUNS`).
- **V463** A stream grows with points, not events (gates F, G): the run log keeps a running σ once a minute for each point and tool, plus every final value; a repeated message is said once, then counted, the count in the point's ending event and its attempt.
- **V464** `--journal` keeps every event but heartbeats, and its help states its rate (gate I): it is for replay and tests, so it keeps what a watcher sees; its cost is said, not bounded.
- **V481** `heimdall runs JOB` is `-i JOB`: a bare listing stays a listing, not a live refresh. Gave up: a self-refreshing `runs`.
- **V482** A relaunch's `--queued-to` is resolved by the command typed, and its id is handed on, so the `[N]` typed names the run seen. Gave up: handing the `[N]` through.
- **V483** The time left is events left over the rate now, each point's events counted once. Gave up: a per-point history fit.
- **V484** `--jobs … --force` stops the least advanced points and puts them back in the run's todo, rerun from their start; progress is done/total, and a point with no total counts 0. Gave up: wall time as progress; letting a stopped point wait for a later `--rerun`.
- **V485** `--clean` removes whole ended chains through `prune`'s remover, keeping any chain a going entry names; the default age is 1 day. Gave up: removing single attempts (a later attempt's `--again` and attempts line would break).
- **V486** The grand queue is a pool of K slots, entered first in, first out by `joined`, with slots counted only from its own members and K in `runs/grand.json`; queues merge by asks to their waiters. Gave up: a machine-wide cap over every job; `--queued-to grand`; K in `machine.toml`.
- **V489** `heimdall runs` lists what ended in the last hours first and the current list last, so the live runs sit by the prompt (the developer, 2026-12-01). Gave up: the current list first.
- **V615** A run is a tree, state up and asks down (design 29): each node overwrites its present in place (`live.json`, `state.json`, `launch.json`) and appends its history apart; a watch reads the present. Gave up: a Slurm watch replaying every worker's events.
- **V616** A one-configuration worker is its run's manager, each phase a child whose events are relayed to its bus and whose end is carried to the next: one process's entry, socket, keys and verdict (2026-12-14, (b)). Gave up: the watch onto state in the same step.
- **V617** A local run is watched from its socket; state files are a Slurm launch's and one point's watch (2026-12-14, over design 29's decision 4): the relay keeps the socket whole, and a plot job has no launch. Gave up: retiring the socket, losing live tool lines.
- **V619** A job's account is its own, `jobs/<id>/events.jsonl` in its launch; a Run's runs are its launches, `[run] log runs` kept (design 29). Supersedes V397 and V588's `run.jsonl`. Gave up: one `run.jsonl`, which a run's several processes could not share.
- **V622** The `watch` and `stop` commands are removed, parsers and handlers both, not hidden: `groups.GONE` refuses each naming `heimdall runs -w` or `-s` (design 30). Gave up: hidden aliases.
