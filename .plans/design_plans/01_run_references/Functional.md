# 01 · Functional spec · ripe to clear

What the user types, and what Heimdall answers.

## 1 · A run reference · closed 1.1, 1.2, 2.1, 2.2

One token, read by its form alone: never by its size, and never by what is live at that moment.

| Typed | Names | When it names nothing |
|---|---|---|
| `7` (digits only) | the live run `[7]` of `heimdall runs` | refused. The message lists the live runs. If some id ends in `7`, the hint says `id:7` |
| `pid:4242` or `p:4242` | the run whose worker has process id 4242 | refused |
| `id:5322` | the run whose id is `5322`, or ends in `5322` | refused. Several matches are listed, up to five, with "name more of it" |
| `20261114-0930-lab-e17e`, `e17e`, `lab-e17e` (any text holding a letter or a dash) | the same as `id:` with that text | the same |
| `p12`, `pid12`, `pid:`, `id:` | nothing | refused: "a run is `N`, `pid:N` or `id:<tail>`" |

**Where it applies.** Every option that takes a run takes every form:

| Command | Options |
|---|---|
| `heimdall run` | `--queued-to` |
| `heimdall runs` | `--resume`, `--forget`, `--dispatch`, `--again`, `--resume-queue`, `-i` |
| `heimdall watch` | `-i`, and the positional (below) |
| `heimdall stop` | `-i`, and the positional (below) |

`--pid N` stays on `watch` and `stop`, meaning `pid:N`.

**The positional of `watch` and `stop`.** It is a run reference when it is digits only, or starts `pid:`, `p:` or `id:`. Anything else is a config, as today. A config is never all digits, since it is `<A>/<E>` or a path.

```
heimdall watch 2              # follows [2]
heimdall watch pid:4242       # follows that worker
heimdall stop id:e17e         # asks that run to stop
heimdall watch Demo/jets      # a config, as today
```

**Examples of the change.** Today, with three runs live:

| Typed | Today | After |
|---|---|---|
| `heimdall runs --again 5322` | the run whose id ends in `-5322`, since `[5322]` is past the list | refused: `no live run [5322]`; hint: `id:5322 is the run 20261113-…-5322` |
| `heimdall runs --forget 1114` | the run whose id contains `1114` (its date), if it is the only one | refused: `no live run [1114]`; no id ends in `1114` |
| `heimdall watch 2` | `2` is read as a config | follows `[2]` |

**Done when.** The three rows above hold. `heimdall stop pid:4242` and `heimdall stop --pid 4242` do the same thing. TAB after `--again ` offers the live numbers and `id:`, and TAB after `pid:` offers the live workers' process ids.

## 2 · `queued-to` in the errand file · closed 3.1, 3.2

```toml
[heimdall.run]
queued-to = 2           # as heimdall run … --queued-to 2: the live run [2]
# queued-to = "pid:4242" or "id:e17e" also work (§1's forms); false is none, the default
```

| When | What happens |
|---|---|
| `heimdall run <A>/<E>` with the key, and `[2]` live | the run checks and returns at once, queued behind `[2]`. `heimdall runs` shows it queued, behind `[2]`'s id |
| the key names no live run | refused: `[heimdall.run] queued-to = 2 names no live run`; hint: `--set heimdall.run.queued-to=false runs it now` |
| `--queued-to 3` on the command line | the command line wins |
| `--set heimdall.run.queued-to=false` | not queued, this once |
| `--plan`, `--why`, `--show-config`, `heimdall check`, `heimdall status`, `--only plot` | the key is passed over, and one line says so: `[heimdall.run] queued-to passed over: this command queues nothing` |
| `heimdall runs --resume N`, `--again`, `--resume-queue` of a run from that file | it starts without waiting. A relaunch never queues, as with the flag today |
| a sweep | its first run queues behind the target, as with the flag |
| `heimdall cluster` | the key is never read: it is under `[heimdall.run]` |

The index is read once, when the job starts. The run it names is written into the entry by its id, so nothing later reads the index again.

**Done when.** With `queued-to = 2` and two runs live, `heimdall run <A>/<E>` returns at once and `heimdall runs` shows it queued behind `[2]`. `--plan` plans and prints the pass-over line. A resumed run of that file starts without waiting. `heimdall check` passes. With one run live, the job is refused, naming the key.
