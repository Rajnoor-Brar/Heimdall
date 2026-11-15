# 10 · Queueing from the errand file

Source: `Prompt.md` item 10: "`errand.queue_to = <live_run_index>` (default = False), to queue to or add to queue of the live run." Stage 1, expanded for a design plan, then answered by the developer on 2026-11-13. No code changed.
Read: `run-queue`, `live-runs`, `watching`, `settings-errand`, Issues (I-134, I-143). Code checked where cited.

## Decided (2026-11-13)

**The existing option, allowed in a file, under `[heimdall]`.** The developer's words: queueing is already there; a live index only says which run to queue behind; put it under `[heimdall]`.

```toml
[heimdall.run]
queued-to = 2        # the live run [2], as heimdall run … --queued-to 2
```

So there is no new key and no new mechanism. `--queued-to` exists, and `[heimdall]` already hands a command its options by name (V188). What changes is one list: `queued_to` is refused there today as "a target: what this one command acts on, which a file does not set" (`cli.py`, `NOT_PREFERENCES`), by the decision of 2026-10-25 that `[heimdall]` keeps preference switches only. On the developer's word, `queued_to` joins what a file may set. The other targets stay refused.

Not taken: `[errand] queue_to`, and the policy form `true | false` (queue behind whatever is live) that this file first recommended.

## What holds today

- `heimdall run CONFIG [cfg] --queued-to ID|N` queues a run behind another. It is refused after a run that has ended or is lost, after a cluster submission, and with `--plan`, `--why`, `--show-config` and `--only plot`.
- `runs.again` leaves `--queued-to` out of a run's own command, "so `--resume` and `--again` never queue".
- `[heimdall]` is read for the commands in `cli.FLAGGED`: `run`, `plot`, `cluster`, `status`, `watch`, `stop`. Only `run` has the option.

## What must come with it

These are the costs of a target written in a file. Each is a rule the change needs, with its check.

1. **A relaunch ignores it.** `--resume`, `--again` and `--resume-queue` run from the record's config snapshot. The flag is stripped from the command for this reason; a key in the snapshot is not. Without the rule, a resumed run waits behind whatever is `[2]` at that moment. Severity: high if missed.
2. **A look ignores it.** `--plan`, `--why`, `--show-config`, `check`, `status` and `--only plot` read the same file. The flag is refused with them; the key must be passed over, with one line saying so, or a file that sets it can never be planned.
3. **The index is read once.** `[N]` is a place in the live list, made again for every command. The key is resolved when the job starts, and the run it named is written into the entry (`queued_to`, as today). Nothing later reads the index.
4. **Past the list, or after an ended run.** The flag refuses both. From a file the same refusal stops a job the user did not type a target for. Proposed: the same refusal, naming the key and `--set heimdall.run.queued-to=false`. Decision Q10.5.
5. **The value's forms** are item 2e's: `2` is the live `[2]`, `"pid:4242"` a process, `"id:5322"` a run. `false` is none, the default.
6. **The command line wins.** `--queued-to` over the key. "Not this time" is `--set heimdall.run.queued-to=false`.
7. **A sweep** queues its first run to the target, as the flag does.
8. **`heimdall cluster`** has no such option, so the key under `[heimdall.run]` never reaches it.
9. In no identity and no seed.

## The caveat that stays

A live index in a file means a different run each time the file is run, and nothing once committed. The developer has chosen it knowing that; rule 3 keeps the damage to "which run did it queue behind", which `heimdall runs` shows. A file that should always wait for the machine wants the policy form; that is an issue for later, not this change.

## Done when

With `[heimdall.run] queued-to = 2` and two runs live, `heimdall run <A>/<E>` returns at once and `heimdall runs` shows it queued behind `[2]`. `heimdall run <A>/<E> --plan` plans, and says the key was passed over. A paused run of that file, resumed, starts without waiting. `heimdall check` passes. With one run live, the job is refused naming the key.

## Decisions

All answered on 2026-11-13.
- **Q10.1:** above.
- **Q10.5: refused.** When the key names a run that is not live, the job does not start. The message names the key and `--set heimdall.run.queued-to=false`. A file that says "wait" never runs beside what it meant to wait for.
- Q10.2, Q10.3 and Q10.4 belonged to the policy form and are moot.
- From Q2.6: a process may also be written `"p:4242"`.

**Order.** After 2e, whose forms its values take. Small: one list, the two ignore rules, their tests. Overlaps: I-143 (move a run already queued), I-134 (with `--plain` a sweep is one process, with no worker to queue), I-140.
