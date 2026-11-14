---
id: live-run-references
summary: a run is named by its form alone, N, pid:N or id:<tail>, wherever a command takes one; an errand file may queue its run with [heimdall.run] queued-to
affects: run-queue, live-runs, errand-file
---

**Now holds:** one token names a run, read by its form before anything live is read (`cli.run_ref`). Digits are the live `[N]` of `heimdall runs`. `pid:N` or `p:N` is the live run of that worker, and a paused run, having no worker, is refused with its `[N]`. `id:<t>`, or any text holding a letter or a dash, is the run whose id is `<t>` or ends in it; two such runs are refused, up to five listed. Anything else (`p12`, `pid12`, `pid:`, `id:`, a colon elsewhere, nothing) is refused with "a run is N, pid:N or id:<tail>". Digits past the live list are refused as `no live run [N]`, and the hint says `id:<digits> is the run <id>` when one id ends in them. Every option that takes a run takes every form, with `metavar` `RUN`: `heimdall run --queued-to`, and `heimdall runs --resume`, `--forget`, `--dispatch`, `--again`, `--resume-queue`, `-i`; and `heimdall watch` and `heimdall stop`, by `-i` or by their positional when it is digits or starts `pid:`, `p:` or `id:` (a configuration, `--file`, `--pid` or `-i` beside it is refused; a config named by digits is `./<digits>`). `--pid N` there is `pid:N`. TAB offers the live numbers, `id:` and `pid:`, then the ids or the live workers' pids behind them.

*`queued-to` in a file.* `[heimdall.run] queued-to = 2` (or `[heimdall]`'s; any of the forms, `false` for none) is `heimdall run --queued-to 2` given by the file. A typed `--queued-to` wins, and `--set heimdall.run.queued-to=false` runs it now. A key that names no live run is refused: `[heimdall.run] queued-to = N names no live run`, hint `--set heimdall.run.queued-to=false runs it now`. The index is read once, by the command typed: a worker never takes the key from its file, and waits for the id its argv names. `--plan`, `--why`, `--show-config` and `--only plot` pass over the key with one line, `[heimdall.run] queued-to passed over: this command queues nothing`; a typed `--queued-to` with them is refused, as before. `heimdall check`, `status` and `cluster` never read it. A relaunch (`runs --resume`, `--again`, `--resume-queue`) of a file that sets the key itself adds `--set heimdall.run.queued-to=false`, so it starts without waiting; of a file without it, nothing is added.

**No longer holds:** digits past the live list may be an id's tail (`--again 5322` was the run ending `-5322`); an id may be found by a substring (`--forget 1114` was the one run whose date held it); `runs --resume`, `watch -i` and `stop -i` take only a number; `watch 2` reads `2` as a config; `queued-to` is a target a file never sets.

**Decisions:**
- **V299** One resolver for every option that names a run, `cli.run_ref`, returning (entry, state, its live number or None).
- **V300** A run's name is read by its form alone, never by a number's size or by what is live: digits, `pid:`/`p:`, `id:` or text with a letter or a dash, in that order, and the rest refused with the forms.
- **V301** Digits that name no live run are refused, never taken as an id's tail; the hint names `id:<digits>` when one id ends in them, or how many do, before the live list.
- **V302** `queued-to` is the one target a file may set, and `false` is its "none": a relaunch's "not this time", and the user's.
- **V303** A relaunch says `--set heimdall.run.queued-to=false` only when its file sets the key itself (imports are not read), so a run of an older checkout is never handed a key it would refuse.
- **V304** A look passes over the file's key with one line; a typed `--queued-to` with a look is refused, since the user asked for both.

**Stable pages need:** [run-queue](../stable/internals/run-queue.md) and [live-runs](../stable/internals/live-runs.md): the forms of a run's name, where each option took `ID|N` or `N`; run-queue: `queued-to` in a file. [errand-file](../stable/guide/errand-file.md): `queued-to` among [heimdall]'s preferences, the one target a file sets.
