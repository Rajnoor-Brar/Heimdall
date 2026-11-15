# 01 · Design spec

How it works inside.

## Today

- `cli.entry_of(ref)` (`cli.py:2297-2318`): digits are tried as the live `[N]` (`live_at`, `cli.py:2193`). If that fails and some id ends in the digits, it falls through to the id search. That search takes an exact id, else a tail (`endswith`), **else a substring** (`text in e.id`, `cli.py:2310`).
- `watch -i` and `stop -i` are `type=int` (`cli.py:266, 342`). `--pid` is `type=int` (`cli.py:265, 341`). `runs --resume` is `type=int` (`cli.py:279`). The others are strings that go through `entry_of`.
- `run --queued-to` resolves its target once (`cli.py:1062`) and hands the worker the target's id (`cli.py:1074`). A relaunch strips the flag (`cli.py:1130`).
- `[heimdall]` hands a command its options by name. `NOT_PREFERENCES` refuses `queued_to` as "a target" (`cli.py:3217-3218`).

## The resolver

One function, in `cli.py` beside `live_at` (or in `house.py` if that reads better), replacing `entry_of`:

```python
def run_ref(text: str) -> RunRef:
    """A run named by its form alone (doc:run-queue): digits → the live [N]; pid:N / p:N → that worker;
    id:<t>, or any text holding a letter or a dash → the id that is <t> or ends in it. Refused otherwise."""
```

- It returns what `entry_of` returns today: `(entry, state, number)`. Callers do not change shape.
- The form is decided first, by a regex on the text: `^\d+$`, `^(pid|p):\d+$`, `^id:.+$`, `[A-Za-z-]`. Only then is the registry read.
- **Digits:** `live_at(int(text))`. On failure the hint is built: if exactly one id ends in the digits, the hint names `id:<digits>` and that id. Nothing is returned for it.
- **`pid:`:** the live run whose hello names that pid (`house.live_runs()`, as `cli.py:2315` reads it). It is refused when the pid is not a live worker's. A paused run has no pid; it is refused, with the hint `heimdall runs` to show its `[N]`.
- **An id:** an exact match, else one tail match. Several tails are listed, up to five. **No substring match.**
- **Anything else** (`p12`, `pid:`, `id:`, the empty string) is refused with the grammar.

`watch -i`, `stop -i`, `runs --resume` and `--pid` become `type=str`, or a small argparse type that keeps the text. `--pid N` is read as `pid:N`. `running_at(index, verb)` (`cli.py:2204`) takes the resolved entry, not the index.

**The positional of `watch` and `stop`.** In `cmd_watch` and `cmd_stop`, before the config is resolved: if `args.config` matches `^\d+$` or starts `pid:`, `p:` or `id:`, it is a reference, and a `configuration` beside it is refused. "A config is never all digits" holds because a config is resolved as `<A>/<E>` or as a path (`paths` / `config.resolve`). The implementer checks that no Assignment or errand name is all digits in the fixtures. If one is, the reference wins, and the error says to write it as `./<digits>`.

## `queued-to` in a file

- `queued_to` leaves `NOT_PREFERENCES` and joins what `[heimdall]` may set for `run`. Its value goes through the same `run_ref` as the flag, so the forms are one.
- `false` (TOML boolean) means none. Any other non-string, non-integer value is refused by the existing preference validation.
- **Precedence:** the flag over the key, as for every `[heimdall]` option (V188).
- **A look passes over it.** The commands that refuse `--queued-to` today (`cli.py:1060`: `--plan`, `--why`, `--show-config`, `--only plot`), and `check` and `status`, drop the key before it is resolved, and say so once.
- **A relaunch ignores it.** The three relaunch builders (`--resume`, `--again`, `--resume-queue`; see `cli.py:1130`) add `--set heimdall.run.queued-to=false` to the argv they relaunch. This is the same "not this time" the user types, so there is one mechanism and it can be tested.
- **No new entry field.** The entry already holds `queued_to` as an id (`runs.py:73`).

## What this does not touch

The registry's format and `runs.VERSION`. The queue's waiting logic (`wait_turn`, `cli.py:1175`). Any identity or seed. `heimdall cluster`.

## Overlaps

I-143 (moving a run that is already queued) uses `run_ref` when it is built. I-134 (with `--plain` a sweep is one process, with no worker to queue) is unchanged. 03 (plot jobs) uses `run_ref` for `watch` and `stop` of a drawing.
