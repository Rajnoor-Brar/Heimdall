# Design 34 · 01 · The pages

The frame and how a command runs are in [00](00_Plan.md). Layouts are for 110 columns and up; each page says what it becomes below that.

## Run

```
┌ command ───────────────────────────────────────────────────────────────┐
│ heimdall run  lab/jets pdf --points pth08 -D errand.events=2000000      │
│                                                        Plan     RUN    │
│ with  points  stages  rerun  keep  mark  intensity  more ▾             │
│ points   pth08        24 points: pth08 … pth13_nlo                     │
└────────────────────────────────────────────────────────────────────────┘
┌ errands · 6 ───────────────┐┌ lab/jets ────────────────────────────────┐
│ lab  ─┬─ jets          12  ││ ● pdf      24 points · 10M   PDF sweep   │
│       ├─ shapes         5  ││ ○ single    1 point · 100k   baseline    │
│       └─ old   does not load│ Options                                  │
│ Demo ─── jets           4  ││ events    2000000      file: 10000000    │
└──────────────────── / find ┘└──────────────────────── 12 configurations┘
```

- **The line is the truth.** Choosing, toggling and typing all edit it, and typing in it moves the tree and the chips. A line that parses to nothing known says so.
- **Tree:** `configs.ls_rows`, by assignment, loaded beside the screen; a file that does not load is listed, its error in the card. `/` filters.
- **Card:** configurations with their description; points and events are shown for the chosen one alone, from its plan, since planning all is slow. A configuration a plain `heimdall run` would run is marked.
- **Options:** the `[errand]` values the configuration resolves to (`--show-config`'s source), each beside the file's own; a change adds `-D`. `+ another key` searches the schema and shows its meaning.
- **Chips:** `run`'s flags, the frequent ones in the row and the rest under `more`, generated. One that takes a value opens a field under the row, with its choices when it has some.
- **Plan** shows `--plan`'s output over the page, with Why and Resolved values (`--why`, `--show-config`) beside it. **Run** launches.
- **Under 110 columns:** command, then the tree; `enter` opens the card over it.

## Runs

```
┌ current · 3 ───────────────────────────────────────────────────────────┐
│ RUNNING  lab/jets/04_pdf         pdf · direct · here · attempt 1       │
│   points 1/24 · 1 failed · 9 at work  ━━╺━━━━━  10 %  12,652/s  ETA …  │
│   Watch   Pause   Stop                                                 │
│ PENDING  lab/shapes/02_nlo       slurm · 2 foremen pending 7 min (…)   │
└────────────────────────────────────────────────────────────────────────┘
┌ past · 10 ─────────────────────────────┐┌ lab/jets/03_pdf ─────────────┐
│ DONE     lab/jets/03_pdf   24/24  1 h  ││ DONE  pdf · attempt 2 of 2   │
│ FAILED   Demo/jets/02_pdf   1/2   6 min││ Record  Logs  Status         │
│ 33 Heimdall 2 Runs not listed · which? ││ Plot  Stats  Rank  Report    │
└──────────── latest 10 ▾  all states ▾ ─┘└ Run again  Mark  Compare … ──┘
```

- **Current:** live, pending, paused, waiting and queued Runs, a card each. Live numbers are from `overseer.state`; the selected card shows its actions.
- **Past:** a line a Run: verdict, name, points, time run, when, cause. From `attempts.jsonl`. A Run of another work dir has its title before its name.
- **The Run's card:** its attempts and stages, its mark, and actions that open their page with this Run filled in.
- **Filters:** the CLI's own (`--5` … `--month`) and by state.

| State | Actions, and what each runs |
|---|---|
| running, pending | Watch · Pause (`runs -p`) · Stop (`runs -s`), then Kill (`runs -s --force`) |
| paused | Watch · Resume (`runs -r`) · Stop |
| waiting, queued | Watch · Stop |
| lost? | Record · Logs · Run again |
| ended | Record (`show`) · Logs (`log`) · Status · Plot · Stats · Rank · Report · Run again (`run A/E/R`) · Mark · Compare with … (`u-rec diff`, the second Run picked next) |

- **Under 110 columns:** one list; `enter` opens the card over it.

## Watch

```
┌ lab/jets/04_pdf ───────────────────────────── pdf · slurm · attempt 1 ─┐
│ RUNNING · points 1/24 · FAILED 1 · begun … · elapsed … · ETA …         │
│ events 20.3M/200M  ━━━━╺━━━━━━━━━━━━━  10 %  12,652/s                  │
│ stages  pre ✓   points 10 %   combine   post   stats   plot            │
└────────────────────────────────────────────────────────────────────────┘
┌ foremen · 2 ─────────────────────────┐┌ points · 24 ───────────────────┐
│ ▾ f00  node · 9 of 9 busy · 7,192/s  ││ failed   pth08p5  rivet exit 2 │
│   w01  pth09   10 min                ││ running  pth09    42 %   w01   │
│     pythia ━━━━╺━━━  42 % generating ││ waiting  20 points             │
│     rivet  ━━━━╺━━━  41 % analysing  ││ done     pth08    10M          │
│ ▸ f01  pending 7 min (Priority)      ││                                │
└──────────────────────────────────────┘└──────────────── / find  all ▾ ─┘
┌ log · 2 ─────────────────────────────────────────── warning and above ▾┐
└────────────────────────────────────────────────────────────────────────┘
```

- **The prototype's job, point and stage** become foreman, worker with its point, and tool. A run-level stage at work takes the worker's place while it runs. The Run's own stages are the strip in the header.
- **Foreman cards** open and close; a direct Run's one foreman starts open. An open card's body is one line-drawn widget, so its cost is the rows in view and not the workers.
- **Points:** failed first, then running, waiting (one line), done; a chosen one opens its record or its tasks' logs (`l`).
- **Log:** folded to its title while it holds nothing, opened by its first line. The criticality is chosen there.
- **Density:** `compact` a line a worker; `normal` a line a tool; `full` adds counts, rate, memory and each number's method.
- **Unheard, lost, pending** keep today's words. An ended Run shows its last view and its verdict, with the Runs card's actions.
- **No Run chosen:** the live ones to pick from, not an empty page.
- **Under 110 columns:** the header, then one of workers, points or log, by chips.

## The command pages

```
 plot   stats   rank   report   overlay
┌ rank ───────────────────────────────┐┌ output ─────────────────────────┐
│ a Run's leaderboard, marginals …    ││ $ heimdall u-res rank …         │
│ RUN  lab/jets/03_pdf       EXECUTE  ││                                 │
│ --by   loss                         ││  #  point     loss              │
│ --sets  --by  --baseline  --trim    ││  1  pth09     0.214             │
│ heimdall u-res rank lab/jets/03_pdf ││                                 │
└─────────────────────────────────────┘│                                 │
┌ Runs ───────────────────────────────┐│                                 │
│ lab ─┬─ jets ─┬─ 04_pdf   RUNNING   ││ exit 0 · 0.8 s                  │
└────────────────────────────── / find ┘└──────── y copy  f full screen ─┘
```

| Page | Commands |
|---|---|
| results | `plot` · `stats` · `rank` · `report` · `overlay` |
| records | `show` · `log` · `status` · `diff` · `mark` · `reproduce` · `clean` |
| library | `list` · `verify` · `adopt` · `prune` · `archive` · `reinstate` |
| sites | `site` · `retrieve` · `unify` · `sites` |
| work dir | `ls` · `check` · `explain` · `tools` · `build` · `hepdata` · `setup` · `recognise` · `context` |
| machine | `where` · `stack` · `image` · `bifrost` · `docs` |

With Run and Runs (Watch is `runs -w`) that is 38 of the 42; left out are `cd`, `refresh` and `quit`, which act on the shell itself, and `help`, whose text is the form's.

- **The form** is made from the command's parser: a required argument first, tagged with its kind; flags with a value open a field; the rest are chips. Repeatable arguments have `+` and `−`.
- **The picker** under it follows the argument's kind (`completion.KINDS`): the Run tree, the errand tree, points, a folder's files, schema keys, tools, assignments. A free one has none, and the form takes the height.
- **What was typed is kept** for each command while the app is open, and so is its last output.
- **`ctrl+p`** lists every command with its help, the pages, and the live Runs.
- **Under 110 columns:** the form; executing shows the output over it, `esc` goes back.
