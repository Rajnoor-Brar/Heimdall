---
id: watching
summary: looking before running, subsets, reruns, following a Run, asking it to stop or pause, and a Run's record as a config
code: framework/core/cli/run.py, framework/core/cli/runs.py, framework/core/execution/asks.py, framework/core/watcher/view.py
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
| only some stages | `--stages plots`, or `[errand] stages = ["plots"]`; no pages this time: `--stages pre,points,combine,post` |
| a Run's pages as it ran | `heimdall draw <A>/<E>/<R>` |
| to follow a Run | the console opens as you launch; later `heimdall watch [AER]` (none: what began last), in the terminal; `heimdall -c watch` in [the console](app.md) |
| plain lines (logs, CI) | `heimdall -p watch AER`; `run … --wait` prints them until the end |
| to launch and go on typing | `--detach` |
| the Runs there are | `heimdall runs`; `--5` … `--50`, `--week`, `--month` for ended ones too; `--json` |
| one Run's state, once | `heimdall runs AER` |
| to stop it | `heimdall runs -s AER`: what runs ends by itself, nothing more starts |
| to kill it | `heimdall runs -ss AER`: what runs is ended now, and runs again next time |
| to pause it, and go on | `heimdall runs -p AER`, `-r AER`: no task starts in between, and the Run stays live |
| to cancel one point | `heimdall runs -c POINT AER` |
| fewer or more Slurm jobs, while it runs | `heimdall runs --jobs N AER` (0: no limit) |
| a point's logs | `heimdall runs -l AER POINT` |
| a failed, stopped or lost Run again | the same command, or `heimdall run AER`: its complete points are skipped |
| a name for a Run | `--mark nlo`, a configuration's `mark`, or later `heimdall mark AER nlo`; `key=value` sets a label, `key=` removes it, `--clear` all |
| a desktop notification at the end | `[errand] notify = "desktop"` |
| a point faster | `copies = K` on Rivet; more Pythia threads alone do not help |
| more points at once | `[local] workers = K`; `"auto"`, the default, is as many as fit ([scale](scale.md)) |

`AER` is `<A>/<E>/<R>`, or any unique tail of it.

## A Run while it goes

**It does not need your terminal.** A launch starts an **overseer**, which hands out the work, with a **foreman** and its **workers**, each running one point at a time. Closing the app, the terminal or the connection leaves them running, and Ctrl-C only leaves the view. An ask (`-s`, `-p`, …) works from any terminal, and from any machine that sees the work dir.

**The states** in `heimdall runs`: `live`; `waiting`, for its next overseer's Slurm job; `queued`, in a sweep, before its turn; `done`, `failed`, `stopped`; `lost?`, begun, with nobody working on it and no end, as after a reboot. [How it is told](../internals/runs-listing.md).

**The time left** counts each task's own rate, so Rivet reading Pythia's events counts once. It takes the points to come to be as fast as those that ran, and is absent with nothing to go on; the app's `m` says how each number was made.

**What reruns.** The identity covers cards, argv, binaries, analyses and plugins, events and threads. So a rerun of an unchanged point does nothing, and a changed one reruns by itself. `-D cfgs.pdf.threads=8` makes every point "to run". A changed configuration under a serial you set is refused rather than overwrite: bump it, or `--rerun`.

## A long action: its job

`draw`, `report`, `build`, `reproduce` and the library's `verify`, `adopt`, `archive` and `reinstate` may take minutes, so on a terminal each runs as a **job**: a process of its own, which needs no terminal. The console opens on it. Ctrl-C there leaves it at work, and prints how far it is and its name:

```bash
heimdall watch draw-3      # back to it
heimdall stop draw-3       # end it, as Ctrl-C would; --force at once
heimdall log draw-3        # all it said
```

`heimdall runs` lists the live ones after the Runs. `heimdall -d draw …` follows it in the terminal instead. In a pipe, or as `heimdall -p draw …`, there is no job: the command prints its lines, waits, and Ctrl-C ends it. One that ends within three seconds just prints what it said. The last 20 are kept, in `<work>/.cache/jobs/`.

## A Run as it was: its record

Each Run keeps what its points ran with: `records/<A>/<E>/<R>/configs/` holds the errand file, its imports and cards, with `snapshot.toml`, and what each point was given (`baseline.toml`, a folder a point with its `point.toml` and final cards: [outputs](outputs.md)). A record goes wherever a config does:

```bash
heimdall draw Demo/jets/01_pdf       # its pages: every point it recorded
heimdall show Demo/jets/01_pdf     # complete, or what changed since
heimdall run Demo/jets/01_pdf        # what it misses, with the cards it ran with
```

- **Your configs may move on.** Comment out half the PDFs, edit a card, rebuild the stack: the record still draws all its points. A drawing plans no tool, so it needs no stack but YODA's Python and matplotlib.
- **Restyle it alone:** edit `results/<A>/<E>/<R>/plot.toml`'s `[plot]` and draw again, or use another file's: `heimdall draw Demo/jets/01_pdf --with Demo/talk_pages`.
- **The live config's style on what was recorded:** `heimdall draw <A>/<E>/<R> --with <A>/<E>` draws the Run with the errand file's `[plot]`, `[stats]` and `[ranking]`; `--keep style` writes them into its document.
- **A launch into the same Run replaces its `configs/`,** and says when recorded points are no longer in the config. A serial of its own keeps a Run whole.
- **A mark** is your short name for a Run (`nlo`, `run2.v1`), shown by `runs`, `show` and reports. Never part of an identity.
- **A record without its plot document** gets one, from its snapshot, when first drawn. A record with no snapshot is refused: run it again.
