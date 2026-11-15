# 02 · Plot command: terminal output and run control

Source: `Prompt.md` item 2. Stage 1, expanded for a design plan. No code changed.
Read: `commands`, `plots`, `plot-stage`, `live-runs`, `run-queue`, `live-runs-ends`, `watching`, `first-run`, `settings-errand`. Code checked where cited.

Five changes. The first two are the plot stage's own. The last three touch the run registry, which every checkout reads.

---

## 2a · Labelled blocks with live counters

**Holds today.** `plot.draw` takes a `say` callable and prints one line per fact when a step ends:
- `plot: N of M page(s) drawn; configs in <dir>` (`plot.py:2036`)
- `<who>: statistics of C curve(s), S set(s), B bar graph(s) → <dir>` (`plot.py:1918`)
- `plot: N of M page(s), C curve(s) → <dir>` for mpl (`plot.py:2170`)

Nothing counts while it works. Paint runs in batches and writes one JSON line per page, so a page count is available as it goes, if the lines are read as they arrive.

**Proposed layout** (the prompt's, with the units chosen):
```
configs in /abs/path/.cache/<A>/plots/<E>/<R>
<A>/<E>/<R>
plot (root):  37 of 120 page(s) drawn
stats:        12 of 120 page(s) measured: 480 curve(s), 3 set(s)
              96 bar graph(s) → /abs/path/results/<A>/<E>/<R>/statistics
plot (mpl):   120 of 120 page(s) drawn in 3 set(s)
report:       14 of 31 figure(s) placed · typesetting, pass 1 of 2
```

**Units chosen.**
- **stats: the page.** A page is what Paint reads and what one call of `stats.table.statistics_of` computes. Curves per page vary, so a curve count would jump. Bar graphs are a second counter, since they are a second step with its own total.
- **report: the figure, then the typesetting pass.** Its steps are: resolve sources, draw what is missing, place figures, run pdflatex. Figures have a known total. pdflatex gives no progress inside a pass, so the pass number is shown.

**Design.** A small reporter passed where `say` is passed today, with two renderers:
- on a terminal: each block's line rewritten in place;
- off a terminal (a pipe, a log, `--plain`, `NO_COLOR` aside): one line a stage, at its end. This is today's output with the new labels.

**Found.**
1. *A sweep's runs draw on threads* (`plot-stage`). Lines rewritten in place by two threads interleave. Either one Run's block is live at a time, or the sweep falls back to plain lines.
2. *A run's worker has no terminal.* Its output is a log, and the view is fed by events. For `heimdall watch` to show the plot stage's counters, the stage must emit events, not only print. With 2d this becomes the main path, so the reporter should write events and let the view render them.
3. The prompt's line "<N> of <N> page(s) drawn in <S> page set(s)" for mpl has no live counter. mpl draws in-process, so it can count as root does. Assumed wanted.

**Done when.** On a terminal each block updates in place and ends as one final line. Piped, the output has one line a stage and no escape code. A failed page still prints its own line, as today.

---

## 2b · `heimdall plot --no-stats`

**Holds today.** `heimdall run` has `--no-stats`. `heimdall plot` has `--stats-only` (`cli.py:124`) and no `--no-stats`. `[plot] statistics = false` and `[errand] stats = false` turn it off in a file.

**Found.**
1. **The old numbers would be deleted.** The draw step clears `plots/<set>/<backend>/` and `statistics/<set>/` first (`plot-stage`, step 5). With `--no-stats`, the statistics folder must not be cleared, or redrawing a page removes numbers it did not remake. Severity: high if missed.
2. *Stale numbers beside new pages.* After it, the table is older than the pages. One line must say so: `stats: kept as measured <when> (--no-stats)`.
3. *`legend_metric`* puts a number in the legend, and a `metric` figure is built from the table's rows. Both need the numbers. Proposed: the legend's number is still computed (Paint does it in its ranges pass), and a `metric` figure is drawn from the table on disk, or skipped and said when there is none.
4. `--no-stats` with `--stats-only` is refused.
5. In `[heimdall]` it is already listed as "the study's own setting": `[errand] stats = false` (`cli.py`, `NOT_PREFERENCES`). The flag on `plot` follows the same rule.

**Done when.** `heimdall plot <A>/<E>/<R> --no-stats` redraws every page, leaves `statistics/<set>/` byte for byte, and says the table's age.

---

## 2c · `heimdall.plot.report = true`

**Asked.** In `plot.toml`. When set, `heimdall plot <dir>` also runs `heimdall report <dir>` at its end.

**Holds today.** `[heimdall]` is in the errand file, and gives a command's own options by name (V188, `config.py:1159`). It takes preference switches only: `rerun`, `wait`, `detach`, `plain`, `journal`, `logs`, `replot`, `keep` (`cli.py`, `PREFERENCES`), by the developer's standing decision of 2026-10-25. A key there must be an option of the command.

**Found.**
1. *It needs a flag first.* `[heimdall.plot] report = true` only exists once `heimdall plot` has `--report`. The flag is then a preference switch, and fits the standing decision.
2. *"plot.toml" is ambiguous.* The Run's plot document (`results/<A>/<E>/<R>/plot.toml`) holds no `[heimdall]` table today, and `heimdall plot <A>/<E>/<R>` reads the document, not the errand file. So either the errand file is the source and the key is copied into the document (written once, then kept, carried by `--style-sync`), or only the errand file has it and a record's drawing reads its snapshot. Decision Q2.1.
3. *A partial drawing makes the report draw the rest.* A report draws for itself whatever a section shows and the source has not drawn. So `heimdall plot --sets a` followed by a report draws every other set into the report's cache. The cost must be said before it starts, or the report skipped when `--sets` or `--points` narrowed the drawing.
4. *When pages failed.* Proposed: the report is not built, one line says so, and the exit code is the drawing's.
5. Not built with `--plan`, `--stats-only`, or `--style-sync` without `--replot`. With `--across`, the report is the errand's.
6. *With 1a,* a config that has not opted into a report recipe has nothing to build: refused once, with the line to add.
7. The existing follow-ups are `[errand] plot` and `[errand] stats`. A `heimdall run` that should end in a report would be `[errand] report = true`. Not asked. Decision Q2.2.

**Done when.** With the key set, `heimdall plot <A>/<E>/<R>` ends by building that Run's report and names its PDF. Without it, nothing changes.

---

## 2d · A "plotting" state

**Asked.** A `heimdall plot` can be detached, listed and reattached like other runs, through the existing mechanism.

**Holds today.** `heimdall run` on a terminal starts itself again as a worker (`runs.spawn`) and follows it; `d` leaves it. The registry (`<Himinbjorg>/runs/<id>.json`) has one entry a run. States are the words of `runs.STATES` (`runs.py:51`). A queued run reads its predecessor's state word (`GIVES_TURN`, `HOLDS`). `runs.VERSION` is 2; an entry from a newer Heimdall is listed and never acted on. `heimdall plot` runs in the command's own process and has no entry.

**Found.**
1. **A new state word reaches every checkout.** `runs/` is live state read by every checkout (invariants). An older checkout reading `plotting` does not know the word. `runs.VERSION` must go to 3, so an older Heimdall lists the entry and refuses to act on it.
2. *A state or a kind?* Proposed: the entry gains what it is (`kind = "plot"`), and `plotting` is the state word of such a job while it goes. A waiter treats it as going. Whether a `heimdall run` in its own plot stage also reads `plotting` is a choice. Decision Q2.3.
3. *What applies to a plot job.* `d`, `watch`, `stop`, `--again`: yes. Pause and `--resume`: a drawing has nothing to resume, so `p` is refused there. `--jobs`: refused.
4. **Two drawings of one Run clear and write the same folders.** Nothing guards it today, and detaching makes it likely: a detached plot, then a second `heimdall plot` of the same Run. Needs a lock per Run's results, and the second waits or is refused. Unverified that no lock exists; to check in the round.
5. *A stopped drawing leaves a set half drawn,* since the set's folder is cleared first. True today on Ctrl-C. Listing the job makes it visible: its end line should say which sets are incomplete.
6. *`heimdall plot … --queued-to N`* would follow from the reuse (draw when that run ends). Not asked. Decision Q2.4.
7. *The start-up cost.* A worker and a client for every `heimdall plot` on a terminal adds a spawn and a socket to a drawing that may take five seconds. Decision Q2.5.
8. I-129 (tests that list live runs see the machine's own) bites harder with one more kind of entry.

**Done when.** `heimdall plot <A>/<E>/<R> --detach` returns; `heimdall runs` lists it as `plotting` with its page count; `heimdall watch -i N` shows its blocks; it ends `done` or `failed`. An older checkout lists it and refuses to act. Two drawings of one Run never interleave.

---

## 2e · Run references

**Asked.** Commands take a run's index by default. No guessing between index and PID from the number's size. An explicit form for PIDs. The rule shown before it is built.

**Holds today.**
- `watch` and `stop`: a positional `[config]`, `--pid N`, `-i N`.
- `runs`: `--resume N`, `--forget N|ID`, `--dispatch ID|N`, `--again ID|N`, `--resume-queue ID|N`, `-i N|ID`. `run --queued-to ID|N`.
- `cli.entry_of` (`cli.py:2297`): all digits is the live `[N]`; **if `N` is past the live list and some id ends in those digits, it is taken as that id's tail.** An id is `<date>-<time>-<host>-<4 hex>` (`runs.py:58`), and four hex digits are all decimal about one time in seven.

**Found.** The guess that exists is index against id tail, by whether the number happens to be past the list. So `--again 5322` means run `[5322]` or the run ending `-5322`, depending on how many runs are live. No guess by size between index and PID was found in `cli.py` by search; to confirm in the round.

**The rule proposed.** A run reference is one token, read by its form alone, never by its size or by what is live:

| Written | Means | When it names nothing |
|---|---|---|
| `7` (digits only) | the live run `[7]` | refused, listing the live ones; no fallback |
| `pid:4242` | the run whose worker has that process id | refused |
| `id:5322`, or a whole id | the run whose id is that, or ends in that | refused; several matches are listed |
| anything with a letter or a dash that is not `pid:` or `id:` (`…-e17e`, `e17e`) | an id's tail, as today | refused |

- Every option that takes a run takes all forms: `--queued-to`, `--again`, `--dispatch`, `--forget`, `--resume`, `--resume-queue`, `-i`.
- `watch` and `stop`: the positional is a run reference when it is digits only or starts `pid:` or `id:`; anything else is a config, as today. `heimdall watch 2` then follows `[2]`. A config cannot be all digits, since it is `<A>/<E>` or a path.
- `--pid N` stays on `watch` and `stop`, meaning `pid:N`.
- `p<n>` is rejected: `p12` reads as a typo, and collides with an id's tail.

**Done when.** `heimdall runs --again 5322` with three live runs is refused and names `id:5322`. `heimdall stop pid:4242` and `heimdall stop --pid 4242` do the same. `heimdall watch 2` follows `[2]`. TAB completion offers the forms.

---

## Decisions for the gate

| Id | Question | Recommended (yes accepts it) |
|---|---|---|
| Q2.1 | `report = true` is written in the errand file's `[heimdall.plot]`, and copied into the Run's plot document so a record's drawing honours it? | Yes |
| Q2.2 | Also add `[errand] report = true` as `heimdall run`'s follow-up, beside `plot` and `stats`? | No: not asked; an issue |
| Q2.3 | `plotting` is the state of a `heimdall plot` job only; a `heimdall run` in its plot stage stays `running`? | Yes |
| Q2.4 | `heimdall plot … --queued-to N` is in scope? | No: an issue, since it follows cheaply later |
| Q2.5 | On a terminal `heimdall plot` becomes a worker and a client, as `run` does, so `d` works at any time? | Yes; `--plain` and `HEIMDALL_DETACH=never` stay in-process |
| Q2.6 | The run-reference rule above, `pid:<n>` as the explicit form? | Yes |
| Q2.7 | The units: page for stats, figure then pass for report? | Yes |

**Answered (2026-11-13).**
- **Q2.5: yes.** On a terminal `heimdall plot` is a worker and a client, as `run`; `--plain` and `HEIMDALL_DETACH=never` stay in-process.
- From Q1.1's answer: a drawing that measures nothing leaves existing statistics files as they are. So 2b's first finding is settled the same way for `--no-stats` and for a config with no stats options: one change to the clearing step serves both.
- **Q2.1: changed.** The key is `[plot] make_report = true`. As a plot key it is in the errand file, is written into the Run's plot document, is carried by `--style-sync`, and is in no identity. No `--report` flag and no `[heimdall.plot]` entry are needed. 2c's findings 1 and 2 no longer apply; 3 to 6 stand.
- **Q2.2: changed.** A chain of independent parts, each setting up the next: a run decides whether to plot (`[errand] plot`), and the plot stage decides whether to make the report (`[plot] make_report`). So a `heimdall run` whose plot stage runs also ends in a report, inside its worker. There is no `[errand] report`. It follows that `--no-plot` and `plot = false` mean no report. To settle in the design plan: a report that fails after the pages were drawn ends the job as a failed page does (exit 1), without changing what is said of the points.
- **Q2.3: changed, on the developer's design.** Two classifications:
  - the **state** is the backend's, for coordination. Its words and their meaning do not change: a drawing job is `running` to a waiter, to `--state`'s logic and to an older checkout. It could as well be a number;
  - the **stage** is what a run is doing, and it is what the user sees and types. One word is shown for a run, never both: `plotting`, not `running · plotting`.
  - So 2d's finding 1 no longer applies. No state word is added, an unknown key of an entry goes to its `extra` in an older reader (`live-runs`), and `runs.VERSION` need not rise.
  - The answer as typed says "stage" for both roles; it is read as above. To confirm, with: which option filters by the shown word, and whether a filter for `running` also lists a run that is `plotting`.
- **Q2.4: as recommended.** `heimdall plot --queued-to` is an issue.
- **Q2.6: as recommended, with one more form.** A process is `pid:4242` or `p:4242`. The colon keeps it apart from an id's tail.
- **Q2.7: as recommended.**

**Assumptions.** mpl counts live too. A sweep's concurrent drawings print plain lines. `--no-stats` never deletes a table.

**Order.** 2e first: it is small, and 2d's commands use it. 2b next. 2a and 2d together, since the reporter must emit events for the worker. 2c last: it needs 1a's answer. Overlaps: I-129, I-134, I-140 (one ask channel), I-70 (one stage selector), I-36.
