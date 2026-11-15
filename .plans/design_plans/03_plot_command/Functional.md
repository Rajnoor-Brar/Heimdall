# 03 · Functional spec

## 1 · `heimdall plot --no-stats` · closed 1.1

```
heimdall plot <A>/<E>/<R> --no-stats
```
- Every page is drawn. Nothing is measured, and `statistics/<set>/` is left byte for byte as it was.
- One line says how old the numbers are: `stats: kept as measured 2026-11-12 14:03 (--no-stats)`, or `stats: none measured yet` when there are none.
- A page's `legend_metric` still shows its number: Paint computes it in its ranges pass, as today.
- A `metric` figure is drawn from the `statistics.csv` on disk. When there is none, it is skipped, with one line naming it.
- With `--stats-only`, it is refused: `--no-stats and --stats-only ask for opposite things`.
- It is not a preference: `[heimdall.plot] no_stats` stays refused, naming `[errand] stats = false` (as `NOT_PREFERENCES` says today).

## 2 · One drawing of a Run at a time · closed 2.1

- While a Run is being drawn (by `heimdall plot`, or by a run's plot stage), a second drawing of it is refused:
  `results/<A>/<E>/<R> is being drawn by [3] (pid 4242)`; hint: `heimdall watch 3 follows it`.
- `--plan` takes no lock, since it draws nothing. Nor does `heimdall rank`, which reads only.
- A drawing that crashed leaves no stale lock: the lock is the kernel's (`flock`), and it ends with the process.

## 3 · `[plot] make_report` · closed 3.1 (but its "no report recipe" row: 08)

```toml
[plot]
make_report = true       # a drawing of this errand's Runs ends in its report
```

| Case | What happens |
|---|---|
| `heimdall plot <A>/<E>/<R>`, every page drawn | the report is built, and its PDF is named: `report: … → results/<A>/<E>/<R>/report/report.pdf` |
| `heimdall run`, whose plot stage runs | the same, inside the run's worker. `heimdall watch` shows a `report:` block |
| `--no-plot`, or `[errand] plot = false` | no drawing, so no report |
| a page failed | no report. One line says so, and the exit code is the drawing's |
| `--sets` or `--points` narrowed the drawing | no report, with one line: `make_report: skipped, the drawing was narrowed (--sets)` |
| `--plan`, `--stats-only`, `--style-sync` without `--replot` | no report |
| `--across` | the errand's report |
| the report fails after the pages were drawn | exit 1; what was drawn stays; the points' verdicts are unchanged |
| no report recipe (once 08's `presets = false` exists) | one line: `make_report: no report recipe; [report] or a preset gives one` |

## 4 · The watch view of a stage · closed 4.3

A drawing is shown by the view a run's points already use (`watch.py`, `LiveView` and `PlainView`), in the same grammar: a **stage** is a section, as a point is, and each **step** is a row under it, as a tool is. `heimdall plot` on a terminal (a job, followed), `heimdall watch N` and a `heimdall run` in its plot stage all show it.

**On a terminal** (`LiveView`), each row being redrawn in place:
```
plotting · <A>/<E>/<R> · 0:42
   plot (root)                ━━━━━━━━━━━━──────────   37/120   2.1/s  0:39
   stats                      ━━━━────────────────────  12/120
      ↳ 480 curve(s), 3 set(s) · 96 bar graph(s) → results/<A>/<E>/<R>/statistics
reporting · <A>/<E>/<R> · 0:10
   report       pass 1 of 2   ━━━━━━━━━━━━━━━━━━━━━━━━  31/31
```
- The columns are a tool row's: step, phase, bar, count, rate and ETA (`watch.py:436-455`). The count is in the step's unit: pages for `plot (…)` and `stats`, figures for `report`.
- **Phase** is said only where there is one: the report's `pass 1 of 2` while pdflatex runs (it gives no progress inside a pass, so the bar is full and the phase moves).
- **The note line** (`↳`) is a step's extras: the curves, sets and bar graphs of `stats`, a failed page in red, as a tool's last warning is.
- A finished step leaves its row; a finished stage is printed above, as a finished point is.
- The keys line (`d` leave, `s` stop) stays under everything, as for a run.

**Off a terminal** (`PlainView`: a pipe, a log, `--plain`): one block a stage when it ends, as a point's:
```
── plotting <A>/<E>/<R> ── ok after 1min 12s at Sat 14 Nov 14:03

   plot (root): 120 of 120 page(s) drawn
   stats: 120 page(s) measured · 480 curve(s), 3 set(s) · 96 bar graph(s) → results/<A>/<E>/<R>/statistics

```
and its progress line every few seconds while it runs, as a point's. No escape code.

- A failed page prints its own line at once, above the rows (live) or in the block (plain).
- In a sweep that draws several Runs at once, each section's heading names its Run, as a sweep's points do (V75).
- The units are Q2.7's: pages for stats (bar graphs counted apart, in the note), figures then the pass for the report.

## 5 · A drawing as a job · closed 5.4

```
heimdall plot <A>/<E>/<R>            # on a terminal: a job, followed; d leaves it, s stops it
heimdall plot <A>/<E>/<R> --detach   # returns at once
heimdall runs                        # [2]  plotting  <A>/<E>/<R>  plot (root): 37 of 120 page(s)
heimdall watch 2                     # its blocks
heimdall stop 2                      # stops it; its end line names the sets left half drawn
heimdall runs --again 2              # draws it again
```

| Key or option | On a plot job |
|---|---|
| `d` (leave), `watch`, `stop`, `--again`, `--forget` | as for a run |
| `p` (pause), `--resume` | refused: `a drawing has nothing to resume: heimdall runs --again N draws it again` |
| `--jobs` | refused |
| `--plain`, `HEIMDALL_DETACH=never` | in-process, as today |
| `--plan` | in-process: it draws nothing |

- An older checkout lists a plot job as `running`, and acts on it as on any run.

## 6 · The words (finalised 2026-11-14) · closed 5.3

Three words, three things, none reused:

| Word | Of what | Values | Who reads it |
|---|---|---|---|
| **state** | a run's entry, for coordination | `runs.STATES`, with `running` renamed **`live`**: a process alive and recorded | waiters, the queue's turn rule, `stop`, `watch`. Never shown: a live run always has a stage |
| **stage** | a live run: what it is doing | **`running`** (its points, and its pre and post stages), **`plotting`** (its drawing and measuring), **`reporting`** (its report, by `[plot] make_report`), listed in `runs.STAGES` | the user: shown and typed |
| **step** | a block inside a stage | `plotting`: `plot (root)`, `stats`, `plot (mpl)` (the backend words of `[plot.backend]`); `reporting`: `report` | the blocks, `watch`, the count in `runs` |

A point's `stage` (`pre`, `post`, `combined`, `merged`) is a fourth, older thing, on point events. It keeps its name.

**The states, after the rename** (meanings unchanged, `runs.py:51`):

| Group | Words |
|---|---|
| going | **`live`** (was `running`) |
| waiting | `queued`, `held`, `paused` |
| on a cluster | `submitted`, `on Slurm` |
| ended | `done`, `failed`, `not run`, `stopped`, `exit`, `ended`, `cancelled`, `forgotten` |
| unclear | `lost`, `unknown` |

**The stage is derived, never missing.** An entry's `stage` field is written only for `plotting` and `reporting`. A live entry without one is `running`, so an entry written by an older checkout reads as `running`, as before. A live socket with no entry shows `running (unrecorded)`, as today.

**`running` is never stored as a state.** `runs.state_of` works it out (`runs.py:545`), and an entry holds a state only once it ends or pauses. So the rename changes no file on disk, and an older checkout still shows its own `running` for the same entry.

**Shown.** One word a run, never two: the stage when live, else the state.

| The run | Shown |
|---|---|
| a `heimdall run` running its points | `running` |
| a `heimdall run` drawing or measuring | `plotting` |
| a `heimdall plot` job drawing or measuring, `--stats-only` too | `plotting` |
| either, building its report (`make_report`) | `reporting` |
| queued, held, paused, on a cluster | its state, as today |
| once ended | `done`, `failed`, `stopped`…, as today |

Measuring has no stage of its own: it is part of the drawing (Paint's ranges pass feeds it), and its step is in the count. `heimdall report` run by itself stays in-process, as today, and is in no listing.

**In `heimdall runs`, only the status line changes.** A block keeps its lines, `house.py:704-760`: the machine, work dir and errand; the time; the configurations or records; the **status**; the pid and its commands; the log. The status line's first word is the shown word, and a stage other than `running` adds its step's count after it:

| Stage | Status line |
|---|---|
| `running` | `running · 3 ongoing · 5/12 · 5 done, 0 failed`, as today |
| `plotting`, a run | `plotting · stats 12/120 · 12/12 · 12 done, 0 failed` |
| `plotting`, a plot job | `plotting · plot (root) 37/120` (a plot job has no points) |
| `reporting` | `reporting · report 14/31`, or `report pass 1 of 2` |

`ongoing` is said only at `running`: it counts points. The pid line (`heimdall watch --pid …`, `heimdall stop --pid …`) is shown for every live run, as for a running one today. The step's count is the latest `step` event's, kept in the entry's progress as the Recorder keeps the points' counts.

**Typed.** `--state` takes a state or a stage, as a list (`house.py:600`):
- `--state running`: live runs at their points;
- `--state plotting`: live runs drawing;
- `--state reporting`: live runs building their report;
- `--state live`: all three. The state word, never shown, is typed as the group of its stages;
- `--state queued,paused` and the other states: as today.

Help and TAB completion list the stages, then the states. `--state ru` still completes to `running` (`tests/runner/test_complete.py:185`).

**Colour.** `running` stays `bright-cyan`; `plotting` and `reporting` are `cyan`. `live` needs none: it is never shown.

**Listed** (G4):
- the **current list** (`heimdall runs`, no option) shows a `heimdall plot` job while it is live, numbered `[N]` as a run is. A run in its plot or report stage is shown once, as its run.
- the **history lists** (`--5`, `--10`, `--20`, `--50`, `--week`, `--month`) leave out finished plot jobs. `--plots` puts them in. A finished plot job's id still works for `--again`, `--forget` and `heimdall watch`.

**"The current list"** is what `heimdall runs` shows with no option: the live runs, and those queued, held or paused, numbered `[N]`. It was called "the live list"; with `live` a state, it is renamed, in every help line, hint and message that says it (17 strings in `cli.py` and `house.py`, found by grep of `live list`, `live job`, `live ones`, `live runs`). `-i N` reads "the run [N] of the current list". The state `live` and the list are two words now:
- `live`: a run whose process is alive (a state);
- the current list: `live`, `queued`, `held` and `paused` runs.

**Done when.** Each table row above holds, by a test or by a command run against the fixture work dir and recorded in the round's log.
