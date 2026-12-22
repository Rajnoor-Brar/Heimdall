---
id: views
summary: how a Run is seen: the staff's .state files, the watcher that reads them, the app and the plain lines; who computes which number
code: framework/core/logging/state.py, framework/core/watcher, framework/core/ui
---

# The watcher and the app

Nothing listens on a socket. The staff writes what it knows into files, and every view reads those.

## `.state`

The overseer writes `live/overseer.state`, each foreman `live/foremen/<who>.state`: msgpack snapshots, whole and renamed in, at most every `[runs] state_every` seconds and only when something changed, their `seq` one more each time. At the end they move to `logs/<attempt>/state/`, so an ended Run shows as it last was.

**Every number is made by the staff, with its `method`:** the text that says how it was made. Progress is `core.logging.progress`: a task's, a point's, a stage's and the Run's fraction, by the weights of the errand file. Rates and times left are `core.logging.rate`: a moving average that allows for uneven beats, and for the Run an estimate that says what it rests on (`fleet`, `tail`, `unknown`). `m` in the app shows them.

## The watcher

`core.watcher` turns the files into a view model, for the app and the plain lines alike.

- `find` lists `live/`; the number of foremen and workers is whatever it finds. `view` makes `RunView`, `ForemanView`, `WorkerView`, `PointView` and `ToolView`. `logs` reads logs, `record` a Run's records, `runs` the Runs of the work dirs this machine knows.
- It adds up and estimates nothing; a test looks for arithmetic on a state's field. Its one measurement is how long since it saw a file's `seq` move, by its own clock: past `lost_after`, `unheard <age>`. Another host's clock is never compared with its own.
- A number nothing measured is not shown, never shown as 0.

`heimdall runs -w --plain`, a pipe, and `run --wait` print what changed and the Run's line once a minute (`core/ui/printers/`).

## The app

`core.ui.app.HeimdallApp`, on Textual: a top bar, a rail of nine pages, a key bar. It reads files, writes asks, and does everything else by running the `heimdall` command whose line it shows, as a child process (`child.py`). Leaving it changes nothing of a Run. What a user sees: [the app](../guide/app.md).

- **The commands are the parser's.** `core.cli.app` hands them over (`commands.py`), so a new command or flag is in the app with no line written there. A test holds every command to one page or to a reason to be left out, and each to an entry in `schemas/ui_commands.toml`, which says what it is for and what it touches.
- **A form** (`given.py`, `widgets/form.py`, `widgets/slots.py`) keeps what each argument was given; the line is made of the fields that are filled.
- **Blocking work is in threads** (`errand_facts.py`, `runs_facts.py`, `sites_facts.py`): a page keeps what it shows until the new is read.
- **No flicker:** the same words change nothing, and the screen is laid out again only when something takes another size (`widgets/text.py`). Rates and counts always take six cells (`formatting.fixed`). `tests/core/ui/test_still.py` holds it.
- **A long list** makes a line only when it is seen (`widgets/rows.py`).
- **Its settings** are `machine.toml`'s `[ui]`; the app writes none.

Its screens are held by snapshots compared by `tests/core/ui/snap.py`.
