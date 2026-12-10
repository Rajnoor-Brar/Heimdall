# Round 41 · Drawing: one job graph, one pool, stamps by look; the looks' vocabulary · closed (round 41, 2026-12-05)

[Plan](00_Plan.md). The developer's: plot and stats draw in parallel (2026-12-03); a rerun redraws what a visual option changed (2026-12-04); stats' looks under `[stats]`, apart from `[plot]`, sharing the setting names and not their values (2026-12-04, S1). Decided 2026-12-04: G1–G7, R2, S1. Written as implementation round [41](../../Notes.md#round-41-drawing-and-looks-2026-12-04-to-05-stages-3-to-5) on 2026-12-04, on the developer's order, before round 40's review (overriding R5).

## What runs today (checked 2026-12-03)

| Stage | Where | How it runs |
|---|---|---|
| The engine's numbers for every page | `runner/plot.py` `_computed` | serially in the command's process, one `Reader` reading each YODA file once |
| Plot pages | `plot/mpl/backend.py:85` `draw` | a `ProcessPoolExecutor` of `min(pages, affinity cores, [plot] workers)`, default 4; a new pool per call |
| Compare pages | `stages.draw_compares` | after the run's pages, one figure at a time, each through `backend.draw` |
| Stats, set by set | `runner/measure.py:42` `_tables` | **a serial loop over sets** |
| A set's bar graphs | `plot/figures/bars.py:86` `_drawn` | a pool like plot's, **a new pool per set** |
| A set's landscapes | `runner/statstable.py:324` | serially, in the process |
| A set's summary | `summary_model.summary_of` | HTML, then pdflatex three times, then poppler **one call per page, serially** |
| The report | `runner/report.py:50` `_draw_for` | drawings one after another, each `plot.draw` and `measure.measure` with their own pools; then one pdflatex |

Other facts that bind the design:
- **Order.** A plot page shows statistics in its legend (`_with_statistics`, V160), so numbers come before pages. Stats' own drawings never read a plot page. `stages.on_document` runs plot then stats under one drawing lock per target, and the report after the lock is let go.
- **Start method.** The base's Python is 3.12.15, whose default on Linux is `fork` (probed). During a run's drawing, `session_signals.control_thread` is alive, so the pool forks a process that has threads. Python 3.12 warns about exactly this. Python 3.14, already the system's `python3` here, makes `forkserver` the Linux default.
- **Plugins only work under fork.** `plugins.load` puts a plugin module into `sys.modules` "so a process pool's workers find it" (`plugins.py:24`). That works only because fork copies the parent. Under forkserver or spawn, a worker would not have it.
- **No pyplot.** Every drawing is a `Figure` under `rc_context` (`backend.py:176`, `:208`; `bars_page.py:143`; `landscape.py:84`), so a worker can be reused across jobs without carrying state from one to the next.
- **Same page, same bytes.** PDFs are saved with no date, SVGs with a fixed salt (doc:plot-backends).
- **`[plot] workers`** (`schema/run.toml:780`) already says it bounds "the stats stage's bar graphs" too.

### Measured (probes in the scratchpad, `taskset -c 0-5 nice -n 10`)

- **Pool start-up, 60 small figures on 6 workers:**

  | Start method | Time |
  |---|---|
  | fork | 0.88 s |
  | fork, matplotlib preloaded | 0.28 s |
  | forkserver | 0.66 s |
  | forkserver, preloaded | 0.48 s |
  | spawn | 0.80 s |

  Start-up is a fraction of a second whichever method is used, so it is not where time goes.
- **Typesetting a test's 10-page summary:**
  - pdflatex: 0.25 s a run, 0.75 s for the three;
  - poppler: about 0.2 s a page, **2.0 s for the ten** (one call for all of them takes 1.95 s, so a single call doesn't help; running pages in parallel does).
- **lualatex on today's preamble fails:** `\DeclareUnicodeCharacter` is undefined (it belongs to pdflatex's inputenc). This bears on D11 ([R43](R43_documents.md)).

**Where the time is lost:**
- the serial loop over sets;
- a pool rebuilt per set;
- landscapes and poppler pages done one at a time;
- the report's drawings one after another.

It is not lost in the pool's start-up or in TeX. How long the engine's serial pass takes on a large set has not been measured (Not yet specified).

## The design

### Two stages: compute, then draw

1. **Compute:** the engine's numbers for pages, measuring (round 42's phase 1, in parallel over points), and the chain (sets → cube → analyses). Its output is tables.
2. **Draw:** everything that renders from those tables:
   - plot pages and compare pages;
   - stats views;
   - a document's figures;
   - typesetting, and rasterising a PDF's pages.

Nothing in Draw reads another drawing, except a document's typesetting, which reads its figures, and a page's rasterising, which reads its PDF.

### One job graph per command

A command first lists every drawing it will do as jobs, then runs them in one pool.

```
Job(id     = "by_pdf/view/marginals",
    kind   = "py" | "cmd",            # a function in a worker process | a program (latexmk, pdftoppm)
    run    = ("stats.views", "draw", args) | argv,
    needs  = ("by_pdf/tables",),      # ids it waits on
    writes = (paths,),                # written under a temporary name, renamed when whole
    group  = "set:by_pdf",            # a set's or a document's stamp is written when its group is whole
    label  = "view")                  # what progress counts it as
```

- **One budget:** `slots = min(jobs, the affinity's cores, [plot] workers)`. A `py` job takes a slot in the process pool. A `cmd` job takes a slot too, run from a thread in the parent, since a subprocess needs no worker process. So pdflatex and poppler count against the same bound as matplotlib, and `taskset -c 0-5` stays the machine's limit.
- **One pool per command,** made once, reused by every set, view, document and report drawing in that command. A pool is no longer rebuilt per set.
- **Sets in parallel:** the serial loop over sets goes. A set's jobs run beside other sets' jobs.
- **Order of running:** jobs of one group before the next group's, longest first within a group. So whole sets finish early, and a stop leaves whole sets rather than every set half done.
- **A document:**
  1. its figures, as jobs;
  2. its HTML and TeX, rendered in the parent (cheap, pure);
  3. one `latexmk` job, which needs the figures;
  4. one rasterising job per page, which needs the PDF. At about 0.2 s a page, a 30-page summary takes 6 s serially and about 1 s in six slots.
- **The report** adds its jobs to the same graph:
  - its own drawings (V211);
  - its figures copied from sources;
  - its typesetting.

  A `heimdall` command that runs, measures and then reports therefore draws all of it in one pool.

### Workers

- **Start method pinned to `forkserver`,** preloading matplotlib (Agg) and the drawing modules. This doesn't depend on what Python picks by default (3.12 fork, 3.14 forkserver), and it never forks the run's threads. Decided: G1.
- **Plugins load in the worker, by path.** A job that draws with a plugin names the plugin's file, and the worker calls `plugins.load(path)`. This retires `plugins.py:24`'s reliance on fork.
- **`max_tasks_per_child`** caps a worker's jobs (default 100, in TOML), so a leak in one drawing can't grow for the whole command. Python refuses this option under fork, which is another reason to pin forkserver.
- **Each job draws under its own `rc_context`** and its own `Figure`, as every drawing already does (checked above). A worker reused by plot pages, then views, carries nothing from one to the next.

### Failures and stops

- **A job's failure is its own,** as a page's is today:
  - its traceback is logged (today's `page_log`);
  - every job that needs it is skipped and said ("not drawn: needs `by_pdf/tables`, which failed");
  - its group gets no stamp.
- **A worker that dies** (a segfault in a C extension raises `BrokenProcessPool`):
  - the pool is made again;
  - the jobs that were running are run once more, one at a time, so the one that kills a worker is found and failed alone;
  - the rest go on.

  Today one dead worker loses the whole call. Decided: G4.
- **A stop** (Ctrl-C, `heimdall stop`):
  - no job not yet started is started;
  - running `py` jobs are let finish, up to a grace period, then killed; `cmd` jobs are terminated;
  - groups left incomplete are named, as `say.cleared` names half-drawn sets today;
  - stamps exist only for whole groups (today's "out first, in last", V444).
- **Same bytes whatever the workers and the order:** each job writes only its own files, renamed when whole. A test draws a fixture with 1 worker and with 6 and compares every file's hash.

### Progress

- **One section, `draw`,** replacing today's separate `plot`, `stats` and `report` sections for the drawing part. It counts by kind on one line:

  `draw: pages 212/340 · views 31/48 · documents 1/3 · 4 failed`

  The compute stage keeps its own sections (`measure`, `chain`). Decided: G3.
- At the end, a summary line per group as today ("stats: statistics of N curves, M sets …"), in group order, whatever the order things finished in.

### Locks and other commands

- The drawing lock per target stays (`stages.drawing`): a target's plot and stats groups take it, and the report's groups don't.
- **The budget is per command.** Two `heimdall` commands drawing at once have six slots each under `taskset -c 0-5`. A machine-wide budget across commands would need a daemon or a lock file, and is not in this plan. Decided: G2.

### Keys

- `[plot] workers` stays the one key (D2), read by the graph. Its doc becomes "every drawing a command does: plot pages, compare pages, views, documents' figures, typesetting and rasterising".
- `[plot] max_tasks_per_child` (int, ≥ 1, default 100) and `[plot] stop_grace` (seconds, default 10) are new. Their place under `[plot]` follows D2. If D2 is answered otherwise, they move with `workers`.

## Redrawing when a look changes (the developer's, 2026-12-04)

**Asked:** rerunning stats, by `heimdall … plot` or by stats alone, redraws whatever a visual option changed.

### Today (checked 2026-12-04)

- **Plot pages are always drawn again whole.** `plot._clear` empties `plots/<set>/` before each drawing (`runner/plot.py:406`), so plot has no stale page, and no skipped one either.
- **A set's statistics have one stamp**, `statistics/<set>/inputs.sha256` (`statstable.stamp_of`, `:52`). It hashes:
  - each page's `stats.json`;
  - the whole `[stats]` and `[ranking]`, and the set's own ranking;
  - the formats; whether the bar graphs and the landscapes are drawn;
  - the code (`CODE_FILES`: stats, the engine, the figures' modules).

  When the stamp matches, the whole set is "unchanged since …: kept".
- **So a look change is missed** when its source is outside that list. The set is kept, and nothing is redrawn:
  - `framework/plot/palettes.toml` (every colour of the summary and the bar graphs, `document.REPORT`);
  - a colour map's stops (`framework/plot/colormaps/`, a style's own `[colormaps]`);
  - `schema/latex.toml` (macros, the density levels);
  - the machine's and the work dir's `style.toml`.
- **And a look change inside `[stats]` re-measures everything.** `landscape_map`, `best_n` and `[stats.summary] density` are hashed with the numbers' inputs, so changing a colour map computes the numbers again to draw one figure.

### The design: two kinds of stamp

1. **The numbers' stamp, one per set:** what its tables are made from. The pages' `stats.json`, the statistical keys, the chain's code. It holds no look. When it matches, nothing is measured again.
2. **A drawing's stamp, one per job** (this round's graph): a view, a bar page, a landscape, a document's block, its typesetting. It hashes:
   - its inputs' stamps (the tables it reads, the figures a document includes);
   - **its resolved look:** the values the drawing actually uses, after every layer has merged (the owner's defaults, the machine's and work dir's `style.toml`, the set's, view's and figure's own), with colours as hex and a colour map as its stops;
   - its formats;
   - the drawing code.

   When it matches and its files are whole, the job is skipped.
- **The resolved values are hashed, not files.** Any layer that changes a value used is caught: a token, a palette, a colour map's stops, a style file anywhere. An edit to a key that drawing doesn't use redraws nothing.
- **By construction:** a drawing function gets its whole look as an argument and reads no style of its own. `document.REPORT` and the other palettes loaded at import become part of that argument ([00_Plan](00_Plan.md) § Data, not code, already asks for this). A test changes every look key in turn and checks that exactly the jobs using it get a new stamp, as `test_style_read.py` does for `base.toml`.
- **Where the stamps live:** `statistics/<set>/stamps.json`, job id → stamp. The parent writes an entry after each job finishes whole, so a stop leaves correct stamps for what was finished. The numbers' stamp stays last, as today (V444).
- **A document** typesets again when any of its blocks' stamps changed, or its layout did. Its pages are rasterised again only when the PDF's bytes changed.
- **What a rerun says:**

  `stats: by_pdf: numbers unchanged since 2026-12-03 14:02; 4 views and the summary drawn again (look changed: [views.duet] min_spread)`

  It names the first changed key, found by comparing each job's look with the one stored beside its stamp. It doesn't hash blindly.
- **Flags:**
  - `--restat` (today's): measures and draws everything;
  - `--redraw` (new): draws everything again, measuring nothing.

### Plot pages

The same per-job stamp would let a rerun draw only the plot pages whose look or numbers changed, instead of clearing `plots/<set>/`. Decided (G7): after stats has run on these stamps for a round, i.e. in round 42's close or later, not in round 41.

### Steps (into the round's table below)

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| G-8 | The numbers' stamp without looks; drawing stamps from the resolved look; `stamps.json`; `--redraw` | M | for each look key (palettes, a colour map's stops, `style.toml`, `[stats]`'s look keys): a rerun redraws only its jobs, measures nothing, and names the key; a statistical key still re-measures | G-5, T-3 |
| G-9 | The every-key test | S | each look key changes exactly the stamps of the jobs using it | G-8 |

## Looks: one vocabulary, each owner's values (R2, S1)

The developer, on S1: if the shared part means setting names like `palette` and `colour`, yes; their values stay in each owner's own defaults file. This replaces the first draft's shared value tokens (K9's `tokens.toml`): no value is shared between plot, stats and documents.

- **The vocabulary,** `framework/schema/look.toml`: every look key's name, its type, its accepted values and range. Examples: `colour`, `palette`, `colormap`, `width`, `line`, `marker`, `font`, `size`, `min_spread`.
  - A key with one name means one thing and is checked by one rule, whoever uses it.
  - The data-in-code audit's C2 (look keys' accepted values in code, none in `base.toml`) is closed for the keys this file covers.
- **Each owner's defaults, values of its own:**
  - **plot:** `framework/plot/style/base.toml`, as today;
  - **stats:** `framework/stats/style.toml`. It is new in this round, holding the looks today's stats drawings use: the bar graphs, the landscape, the summary's colours, today in `palettes.toml`'s `[report]` and in module constants (`document.py`'s `A4`, `BODY`, `SMALL`);
  - **documents:** `framework/documents/style.toml` (round 43).
- **One merge, owner by owner.** `plot_style.style_of`, widened to `look.resolve(owner, layers)`. The layers, the most specific winning:
  1. the owner's defaults;
  2. the machine's `style.toml`, then the work dir's: plot's keys at the top as today, a `[stats]` and a `[documents]` branch beside them;
  3. the errand's `[plot]` look keys, or `[stats.look]`, or `[report.layout]`;
  4. a set's;
  5. a figure's, view's or document's own.
- **Neither owner reads the other's values.** A stats view never reads `[plot]`, `[heat]` or `[curves]`; a plot page never reads `[stats]`. Changing plot's palette doesn't move a stats view.
- **A view's formats are its own** (`[stats] formats`, its own default), no longer `[plot]`'s.
- **`[plot] workers`** is not a look. It bounds every drawing (D2), and its doc says so.
- **The drawing stamp** (G5) hashes the look `resolve` returns for its owner.

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| T-1 | `schema/look.toml`: the keys plot and today's stats drawings use, with types, values and ranges; `check_style` reads it | S | every key of `base.toml` and `stats/style.toml` is in it (a test); a wrong value refused naming the key, as today | round 40 closed |
| T-2 | `look.resolve(owner, layers)`, `stats/style.toml`, the `[stats]` branch of `style.toml` | M | today's plot pages and stats drawings get byte-identical looks (fixtures' hashes); a `[stats]` key in a work dir's `style.toml` moves a stats drawing and no plot page, and the reverse | T-1 |
| T-3 | Today's stats drawings (bars, landscape, summary) read their look from `resolve("stats", …)`, not module constants or `palettes.toml`'s `[report]` | S | same bytes as before T-3; the every-key test (G-9) covers `stats/style.toml` | T-2 |


## Steps (the round's outline; sized by files touched)

This round goes before stats (round 42), since measuring in parallel uses the pool. The looks' steps (T-1–T-3) are in § Looks.

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| G-1 | `framework/draw/graph.py`: `Job`, the graph, its checks (a cycle, a missing need, two jobs writing one path, each refused naming the jobs) | S | unit tests on the graph alone | round 40 closed |
| G-2 | `framework/draw/pool.py`: the scheduler, one budget for `py` and `cmd` jobs, forkserver with preload, `max_tasks_per_child`, temporary names | M | a fake drawing of 60 jobs: never more than `slots` at once (each job records its start and end); same bytes at 1 and 6 workers | G-1 |
| G-3 | Failures, a dead worker, a stop, its grace | S | tests: a job that raises; one that calls `os._exit` (the pool recovers and fails that job alone); a stop half way (whole groups stamped, the rest named) | G-2 |
| G-4 | `plot.draw` and `draw_compares` as jobs; plugins by path | M | `tests/runner/test_mpl_drawing.py` and the fixture's pages, same hashes as before the change | G-3 |
| G-5 | Stats as groups: sets in parallel, landscapes and bar graphs as jobs, rasterising per page | M | a fixture of 3 sets: stamps, files and hashes as before; the wall time at 6 workers below 1 worker's | G-4 |
| G-6 | The report's drawings in the same graph | S | the report's tests; `drawn.key` behaves as before (no redraw when nothing changed) | G-5 |
| G-7 | Progress: the one `draw` section | S | progress tests; a run's printed lines | G-4 |

Views (round 42, S-21) and documents (round 43) then add their jobs to this graph, and write no pool of their own.

## Decided (2026-12-04)

- **G1** forkserver, matplotlib preloaded, plugins loaded in the worker by path.
- **G2** The budget is per command; none across commands.
- **G3** One `draw` progress section, counted by kind.
- **G4** A dead worker: the pool remade, the running jobs retried one at a time, only the killer failed.
- **G5** Two stamps: the numbers' (no look) and one per drawing job (its resolved look, inputs, formats, code).
- **G6** `--redraw` beside `--restat`.
- **G7** Plot pages on the per-job stamps only after stats has run on them for a round.
- **R2** This round builds the looks' vocabulary and the one merge (§ Looks); the data-in-code plan moves the rest of the framework onto it later.
- **S1** Stats' looks live under `[stats]`, plot's under `[plot]`; they share the vocabulary (key names, types, accepted values), never values (§ Looks).

**Assumptions that stand:** compute finishes before any drawing starts; a document's HTML and TeX render in the parent; rasterising stays poppler's, a job a page; the engine's pass stays serial unless measured as the bottleneck.

## Not yet specified

- **The engine's pass on a large set:** how long it takes compared with drawing, on the fixture work dir and on a large synthetic set. If it is a large share, shard its pages by the YODA files they read, so each file is still read once per worker. Measured at G-4's pickup, before any change to it.
- **Memory per worker** with a large heat map: measured at G-2's pickup. If it is large, a `memory` cost on a job lowers how many such jobs run at once.
