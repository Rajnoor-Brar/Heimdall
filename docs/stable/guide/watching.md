---
id: watching
summary: looking before running, subsets, reruns, following a job, and a Run's record as a config
code: framework/core/cli/commands.py, framework/core/ui/screens/watch.py, framework/core/watcher/view.py, framework/core/tools/record.py
---

# Watching, subsets and reruns

| You want | Type |
|---|---|
| to look before running | `heimdall run CONFIG CFG --plan` |
| what would rerun, and why | `--why` |
| each value and where it came from | `--show-config` |
| a subset | `--points 27x920_MSTW08lo,pdf=NNPDF23lo,3` (names, tags, `q=tag`, indices) |
| fewer events, once | `-D errand.events=50000` (dotted keys, in the file's names; repeatable) |
| a finished point again | `--rerun` (with `--points` for one) |
| only the pages | `--stages plot`, `[errand] stages = ["plot"]` (either a look: no job registered, no snapshot rewritten, `--detach` refused), or `heimdall plot <A>/<E>/<R>` |
| no pages after this job | `--stages pre,points,combine,post`, or `[errand] stages` without `plot`; `draw = ["totality", …]` draws those sets only |
| a Run's pages as it ran | `heimdall plot <A>/<E>/<R>` |
| only the post or pre tools | `--stages post`, `--stages pre` |
| plain lines (logs, CI) | `--plain`, automatic when not a terminal |
| to follow a job | `heimdall runs -w [CONFIG [CFG]]`, `heimdall runs -w N`, `pid:N` or `id:<tail>`; one running point: `heimdall runs -w <A>/<E>/<R>/<point>`; a job's account or a `--journal` job's: `--file …` |
| to pause, and go on later | `p`; later `heimdall runs --resume N` |
| to leave a job running | `d` or Ctrl-C; or start with `--detach` |
| to stop the job you follow | `s` (a second: a hard stop, a third: a kill); a job nothing follows (`--plain`, a pipe) stops on Ctrl-C |
| more or fewer names a row in the grids of points that ended before the view began | `machine.toml`'s `[watch] columns` (1 to 12, 5) |
| to stop one from elsewhere | `heimdall runs -s [JOB]` (`N`, `pid:N` or `id:<tail>`; none: your only running job in this work dir) |
| current jobs (live, queued, held, paused) | `heimdall runs`; `--forget N` drops a pause |
| recent jobs of any state | `heimdall runs --5`, `--10`, `--20`, `--50`, `--week`, `--month`; `--state failed,stopped` keeps those states; `--state plotting` the live runs at that stage, `live` every live run; `--plots` adds finished `heimdall plot` jobs |
| one job, and what to do with it | `heimdall runs -i JOB`: its block and, on a terminal, the keys its state takes: watch, stop, set jobs; cancel, dispatch, prioritise; resume, forget; run again (the word typed to confirm) |
| a failed, stopped or lost run again | `heimdall runs --again ID`, from its record's config snapshot, its complete points skipped |
| more or fewer points at once, while it runs | `heimdall runs --jobs JOB M` (or `j`) |
| a run to start when another ends | `--queued-to JOB` (or `[heimdall.run] queued_to` in the file): last in JOB's queue, `--priority` first; a queued run starts early with `runs --dispatch`, moves up with `--prioritise`, or leaves with `--cancel`; `heimdall runs -s --hold` holds the runs behind a stopped one ([the queue](../internals/run-queue.md)) |
| a queue a reboot lost | `heimdall runs --resume-queue N` |
| a drawing in the background | `heimdall plot <A>/<E>/<R> --detach`; on a terminal, `d` while it draws |
| a name for a Run | `--mark nlo`, a configuration's `mark`, or later `heimdall u-rec mark <A>/<E>/<R> nlo`; `key=value` sets a label, `key=` removes it, `--clear` all |
| a desktop notification at the end | `[errand] notify = "desktop"` |
| a point faster | `copies = K` on Rivet; more Pythia threads alone do not help |
| many points faster | `parallelism = K` or `"auto"` |

A run names itself by its form: digits are the current list's `[N]`, `pid:N` a worker, `id:<tail>` (or anything with a letter or dash) an id. A run says `configuring …` while it is planned and `configured: <A>/<E>/<R> … · [N] <id>` once it is accepted, before the view a terminal follows; a refusal is said here, and nothing is started.

The live view fits the terminal: its summary line first (`running R · done D/T · failed F · E ev/s · ~<duration> left`), the running points in full while they fit, else stacked with `… and N more`, the keys always last; a slow rate reads `18/min` or `4/h`.

The time left is the events left (a running point's largest tool total less its done, a point not begun its events) over each running point's fastest tool, summed, so Rivet reading Pythia's events counts once; it assumes the points to start run at today's rate, so it is rough, and absent with nothing to go on. A point held by another session is `held`, not done; one shed by `--jobs … --force` is `requeued`.

`library adopt`, `library verify` and `clean` count on one line of a terminal. A live run's status line shows its stage: `running` at its points, `plotting` drawing or measuring, `reporting` building its report, with the step it is at.

The identity covers cards, argv, binaries, analyses and plugins, events and threads. So a rerun of an unchanged point does nothing, and a changed one reruns by itself. `-D cfgs.pdf.threads=8` makes every point "to run". A changed configuration under a serial you set is refused rather than overwrite: bump it, or `--rerun`.

## A Run as it was: its record

Each Run keeps what its points ran with: `records/<A>/<E>/<R>/config/` holds the errand file, its imports and cards, with `snapshot.toml`, and what each point was given (`baseline.toml`, a folder a point with its `point.toml` and final cards: [outputs](outputs.md)). A record goes wherever a config does:

```bash
heimdall plot Demo/jets/01_pdf       # its pages: every point it recorded
heimdall status Demo/jets/01_pdf     # complete, or what changed since
heimdall run Demo/jets/01_pdf        # what it misses, with the cards it ran with
```

- **Your configs may move on.** Comment out half the PDFs, edit a card, rebuild the stack: the record still draws all its points. A drawing plans no tool, so it needs no stack but YODA's Python and matplotlib.
- **Restyle it alone:** edit `results/<A>/<E>/<R>/plot.toml`'s `[plot]` and draw again, or use another file's: `heimdall plot Demo/jets/01_pdf --with Demo/talk_pages`.
- **The live config's style on what was recorded:** `heimdall plot <A>/<E>/<R> --with <A>/<E>` draws the Run with the errand file's `[plot]`, `[stats]` and `[ranking]`; `--keep style` writes them into its document.
- **A job that runs the same Run again replaces its record,** and says when recorded points are no longer in the config. A serial of its own keeps a Run whole.
- **A tag** is your short name for a Run (`nlo`, `run2.v1`), shown by `runs`, `status` and reports. Never part of an identity.
- **A record without its plot document** gets one, from its snapshot, when first drawn. A record with no snapshot is refused: run it again.
