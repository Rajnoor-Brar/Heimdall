# 03 · The plot command: `--no-stats`, a lock, `make_report`, live blocks, plot as a job

Stage 2, design plan. Source: audit [02 §2a–2d](../../Audit/02_Plot_Command.md), answered 2026-11-13 (Q2.1–Q2.5, Q2.7), refined by G2, G4 and G10 of the [index](../00_Index.md). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## Vetting

| Part | Useful | What the user meets | Cost | Verdict |
|---|---|---|---|---|
| 2b `--no-stats` | high: a redraw after a style change skips the numbers | a faster `heimdall plot` | **XS**: the audit's "high" risk is not there (C1). `_clear(numbers)` runs only inside `_tables` (`plot.py:1906`), and only when measuring (`plot.py:2037`, `table = bool(stats)` at `:1698`) | build first |
| A lock per Run's results | high: two drawings of one Run clear and write the same folders, today, from two terminals | the second drawing is refused, naming the first | S | build before 2d, which makes the clash likely |
| 2c `[plot] make_report` | medium | a drawing, or a run's plot stage, ends in its report | S | build |
| 2a labelled blocks, live counters | medium-high on drawings of hundreds of pages | in the watch view: a section a stage, a row a step (as a point and its tools); a block a stage off a terminal | M. Paint runs 200 pages a process and its output is read only when the process ends (`plot.py:1597`, `capture_output=True`), so live pages need a line-by-line read | build as events, so the terminal and `heimdall watch` show one stream |
| 2d plot as a job | medium: a long drawing can be left with `d` and listed | every terminal `heimdall plot` becomes a worker and a client; `runs` lists drawings | L: a worker for `plot`, a stage on the entry, rules for pause and resume | build last, on 2a's events |

**Concerns that stay, said plainly:**
- **2d adds a spawn and a socket to every terminal drawing.** That is about 0.2 s (a trivial call costs 200–300 ms, per the index's probe) on a drawing that may take 5 s. The developer accepted it (Q2.5). `--plain` and `HEIMDALL_DETACH=never` keep it in-process.
- **2d fills `heimdall runs`.** A drawing a minute becomes an entry a minute. G4 keeps finished ones out of the history lists unless `--plots`. `runs` already shows the recent ones first.
- **2c makes every redraw slower** when the key is on: the report runs pdflatex, and draws what the source has not drawn. It is the study's own choice, set in its file.

## Decisions taken

| Id | Decision |
|---|---|
| Q2.1 | **`[plot] make_report = true`:** a plot key, copied into the Run's plot document and carried by `--style-sync`, in no identity. No flag |
| Q2.2 | **A chain:** `[errand] plot` decides whether a run draws, and `[plot] make_report` whether the drawing ends in a report. No `[errand] report`. `--no-plot` means no report |
| Q2.3 + G2 | **The state is the backend's word,** with `running` renamed `live` (2026-11-14). **A live run's stage** is `running`, `plotting` or `reporting` (the work of `run`, `plot` and the report), shown and typed, one word, never both. `--state live` lists all three. A stage's blocks are **steps**. The table: [Functional](Functional.md) §6 |
| Q2.5 | **On a terminal, `heimdall plot` is a worker and a client,** as `run` is |
| Q2.7 | **Units:** the page for stats; the figure, then the typesetting pass, for the report |
| G4 | **A plot job is in the current list while it goes** (a `heimdall plot` job; a run's plot stage is its run's). **A finished plot job is left out of the history lists** unless `--plots` |
| — | **"The live list" is renamed "the current list"** (2026-11-14), since `live` is now a state |
| G10 | A second drawing of one Run is refused, naming the first |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| The order | `--no-stats`, the lock, `make_report` (round 03a); then blocks and the plot job (round 03b) | the first three are small and independent; the last two share the event stream |
| The live page count from Paint | read Paint's stdout line by line (`Popen`), its stderr to a file | Paint already writes a JSON line a page (`plot.py:1601-1603`); only the reading changes. If Paint does not flush each line, it gains a flush (a Paint rebuild is plot-only and safe) |
| Drawings on a sweep's threads | plain lines, one a step | lines rewritten in place by two threads interleave (audit 2a.1) |
| A narrowed drawing (`--sets`, `--points`) with `make_report` | the report is skipped, with one line | a report would draw every other set itself (audit 2c.3) |
| A report that fails after the pages were drawn | exit 1, as a failed page; the points' verdicts unchanged | Q2.2's note |
| A `heimdall run` in its plot stage | its entry's stage is `plotting` while it draws | G2: the stage is what a run is doing |
| Pause and resume of a plot job | refused, naming `stop` and `--again` | a drawing has nothing to resume (audit 2d.3) |
| `--stats-only` on a terminal | a job, as a drawing is | it can be as long as a drawing |

## Not yet specified

- Phase P4: whether every entry field the plot job needs (`kind`, `stage`) reaches an older reader as `extra` and is shown harmlessly. The live doc `live-runs` says unknown keys go to `extra`. The step's first action is a test that reads a new entry with the old reader's code path.

## Always / Never

- **Always:** one event stream for the terminal, `watch` and the run log; plain output when not on a terminal, with no escape code; a failed page still prints its own line.
- **Never:** a new state word; a rise of `runs.VERSION`; statistics files cleared by a drawing that does not measure.

## Phases

| Phase | Round | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|---|
| P1 | 03a | `plot --no-stats` | `statistics/<set>/` byte for byte after `plot --no-stats`; the age line printed | none | XS |
| P2 | 03a | the lock per Run's results | a second `heimdall plot` of the same Run is refused while the first draws | none | S |
| P3 | 03a | `[plot] make_report` | with the key, `heimdall plot <A>/<E>/<R>` ends with the report's PDF named | P2 | S |
| P4 | 03b | the reporter and its events; the blocks | a TTY shows the blocks updating; a pipe shows one line a step | 01 P1 | M |
| P5 | 03b | `heimdall plot` as a job, stage `plotting` | `plot --detach` returns; `runs` lists it `plotting`; `watch N` shows its blocks | P2, P4 | M |

## Progress

| Phase | Status |
|---|---|
| P1 | not started |
| P2 | not started |
| P3 | not started |
| P4 | not started |
| P5 | not started |
