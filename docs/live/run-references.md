---
id: live-run-references
summary: a run is named by its form alone, N, pid:N or id:<tail>, wherever a command takes one
affects: run-queue, live-runs
---

**Now holds:** one token names a run, read by its form before anything live is read (`cli.run_ref`). Digits are the live `[N]` of `heimdall runs`. `pid:N` or `p:N` is the live run of that worker, and a paused run, having no worker, is refused with its `[N]`. `id:<t>`, or any text holding a letter or a dash, is the run whose id is `<t>` or ends in it; two such runs are refused, up to five listed. Anything else (`p12`, `pid12`, `pid:`, `id:`, a colon elsewhere, nothing) is refused with "a run is N, pid:N or id:<tail>". Digits past the live list are refused as `no live run [N]`, and the hint says `id:<digits> is the run <id>` when one id ends in them. Every option that takes a run takes every form, with `metavar` `RUN`: `heimdall run --queued-to`, and `heimdall runs --resume`, `--forget`, `--dispatch`, `--again`, `--resume-queue`, `-i`.

**No longer holds:** digits past the live list may be an id's tail (`--again 5322` was the run ending `-5322`); an id may be found by a substring (`--forget 1114` was the one run whose date held it); `runs --resume` takes only a number.

**Decisions:**
- **V299** One resolver for every option that names a run, `cli.run_ref`, returning (entry, state, its live number or None).
- **V300** A run's name is read by its form alone, never by a number's size or by what is live: digits, `pid:`/`p:`, `id:` or text with a letter or a dash, in that order, and the rest refused with the forms.
- **V301** Digits that name no live run are refused, never taken as an id's tail; the hint names `id:<digits>` when one id ends in them, or how many do.

**Stable pages need:** [run-queue](../stable/internals/run-queue.md) and [live-runs](../stable/internals/live-runs.md): the forms of a run's name, where each option took `ID|N` or `N`.
