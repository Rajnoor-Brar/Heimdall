---
id: views
summary: the views of a run's event stream: one reducer and a renderer, the same in the run, in heimdall runs -w and over a journal
code: framework/runner/watch.py, framework/runner/watch_reducer.py
---

# The views

The events they show: [events](events.md).

One reducer (`watch.State`) and a renderer on its own thread, the same in the run, in `heimdall runs -w` and over a journal.

- **Live view** (`rich`, on a terminal; `LiveView.render`): it fits its frame to the console's height, read at each refresh. Top to bottom: the summary line (`running R · done D/T · failed F · E ev/s · ~<duration> left`, `State.summary`: a point skipped as complete counts as done, a stopped or held one as neither; the rate is the running tools' added; the time left, `State.eta`, the events left over each running point's fastest tool summed, absent without `run started`'s `point_events` or a rate); a blank line; the running points in full (a heading, a line per tool, `pythia   ·    13:43 · generating ━━╺━━ 26.1k/100.0k 90/s`: its name left-aligned in a box whose right edge meets the time column, its ETA in that column, then phase, bar, count and rate (the rate's column left out where no tool shown has one); a tool's last warning or error under its row, `↳ …`) while they all fit, else stacked, the longest-running first, without notes or blank lines, then `… and N more`, and only when not one fits so, a point a line (its heading and its slowest tool's row); under 4 rows for points (`LiveView.FEWEST`), none; a blank line and the keys, always last. `rich.live.Live` crops what overflows, as a guard only. A heading is `point   34/2520 ·    38:05 · <name>`: the number padded to the total's digits, the time so far right-aligned in the column the tools' ETAs share (its hours once there are some), the name last. A rate is per second from 1/s, else per minute, else per hour (`watch_reducer.rate`: `18/min`, `4/h`); only no rate at all reads `0 ev/s`.
- **What ended before the view began** comes as grids. `State.apply` takes a `snapshot` as one `("ended", groups)` item, and gathers a run's skips until its first point starts or it ends; `watch_reducer.groups_of` sorts them in `GROUPS`' order (complete, held, done, failed, stopped), each `── <n> point(s) <group> (<hint>)` (`--rerun to run them again`; a held one's holder; `heimdall log <A>/<E>/<R>/<point> says why`), then `watch_reducer.grid(names, columns, width)`: rows of `columns` names joined by ` | `, cut with `…` to the console's width in the live view (a cell never under 8: fewer columns first), uncut in the plain view and a log. `columns` is `machine.toml`'s `[watch] columns` (1 to 12, 5 by default: `paths.watch_settings`), the machine's alone, read once by each view; another `[watch]` key is refused, naming the one meant. A point ending while the view is on keeps its block; a live point after the grids is numbered on from them.
- **Plain view** (`--plain`, or no terminal): progress every few seconds.
- **A view never blocks the run.** All printing goes through one thread, so a terminal that stops reading stops the display, not the supervision (V32).

Both print one block per finished point: a heading saying when it ended, then its results path; a failed block names the tool, its exit and the message.

A stage is a section of its own, `── plotting · <A>/<E>/<R>`, never counted among the points: a row a running step (its count, rate, its note under it), a finished step's row gone and its last line kept. The stage's end prints one block, `── plotting · <A>/<E>/<R> ── ok after 1min 12s at …` with its steps' last lines, live and plain alike; a stage that began no step closes saying nothing; a raise closes it `stopped` on Ctrl-C, else `FAILED`. A drawing that ends in a report is two stages, `plotting` closed before `reporting` begins (V350).
