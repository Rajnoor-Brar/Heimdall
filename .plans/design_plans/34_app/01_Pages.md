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
- **Card:** configurations with their description on the line under each; points and events are shown for the chosen one alone, from its plan, since planning all is slow. A configuration a plain `heimdall run` would run is marked.
- **Options:** the `[errand]` values the configuration resolves to (`--show-config`'s source), each beside the file's own; a change adds `-D`. `+ another key` searches the schema and shows its meaning.
- **Chips:** `run`'s flags, the frequent ones in the row and the rest under `more`, generated. One that takes a value opens a field under the row, with its choices when it has some.
- **Plan** shows `--plan`'s output over the page, with Why and Resolved values (`--why`, `--show-config`) beside it. **Run** launches.
- **Under 110 columns:** command, then the tree; `enter` opens the card over it.

## Runs

```
┌────────────────────────────────────────────────────────────────────────┐
│                                                                        │
│   Past · 10                              latest 10 ▾   all states ▾    │
│                                                                        │
│           today 10:28 │ DONE     lab/jets/03_pdf                       │
│            1 h 18 min │ points 24/24                                   │
│              attempts │ 1 stopped 09:40 · 2 done 10:28                 │
│                stages │ points ✓   stats ✓   plot ✓                    │
│                       │                                                │
│                  look │ Record   Logs   Status                         │
│                       │                                                │
│               results │ Plot   Stats   Rank   Report                   │
│                       │                                                │
│                    do │ Run again   Mark   Compare                     │
│                                                                        │
│ ────────────────────────────────────────────────────────────────────── │
│                                                                        │
│       yesterday 21:11 │ FAILED   Demo/jets/02_pdf                      │
│           6 min 41 s  │ points 1/2 · rivet exit 2                      │
└────────────────────────────────────────────────────────────────────────┘
```

- **Two cards, Current then Past,** as the prototype. Each Run is two lines; the selected one opens in place to its attempts, its stages and its actions, grouped by what they are for. There is no third panel.
- **Current:** live, pending, paused, waiting and queued Runs; an open one adds its bar, rate and ETA, from `overseer.state`.
- **Past:** from `attempts.jsonl`. A Run of another work dir has its title before its name; the Heimdall 2 Runs left out are counted in the last line.
- **Filters:** the CLI's own (`--5` … `--month`) and by state.

| State | Actions, and what each runs |
|---|---|
| running, pending | Watch · Pause (`runs -p`) · Stop (`runs -s`), then Kill (`runs -s --force`) |
| paused | Watch · Resume (`runs -r`) · Stop |
| waiting, queued | Watch · Stop |
| lost? | Record · Logs · Run again |
| ended | Record (`show`) · Logs (`log`) · Status · Plot · Stats · Rank · Report · Run again (`run A/E/R`) · Mark · Compare with … (`u-rec diff`, the second Run picked next) |

- **Stop** asks first (00 § How a command runs).
- **Under 110 columns:** the same, its lines cut with `…`.

## Watch

```
┌────────────────────────────────────────────────────────────────────────┐
│                                                                        │
│   lab/jets/04_pdf   slurm · attempt 1                                  │
│                                                                        │
│   RUNNING  ·  points 1/24  ·  FAILED 1                                 │
│   begun 13:52:04  ·  elapsed 10:52  ·  ETA 03:56:43                    │
│                                                                        │
│   events 20.29M/200.00M  ━━━━╺━━━━━━━━━━━━━━━━━━━━━  12,652/s          │
│   stages   points 10 %   stats   plot                                  │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
   foremen · 3    points · 24    log · 2
┌────────────────────────────────────────────────────────────────────────┐
│                                                                        │
│       ▾ foreman 02/03 │ node02                                         │
│           4 of 4 busy │ running 4 · done 00 · failed 0 · 3,120/s       │
│                                                                        │
│ ────────────────────────────────────────────────────────────────────── │
│                                                                        │
│   point 11/24 · 09:58 │ pth07                                          │
│        pythia · 00:00 │ DONE         0.0/s 10.00M ━━━━━━━━━━━━ 10.00M  │
│      rivet · 01:16:51 │ ANALYSING    800/s  6.31M ━━━━━━━╺━━━━ 10.00M  │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

- **The prototype's job card, now a foreman's:** the margin with its rule, the fold, the two header lines, a section a point, a row a tool with its time left, phase, rate, count and bar. A run-level stage at work takes a point's place. The Run's own stages are the strip in the header.
- **One thing at a time, the full width:** foremen, points and log are three views by chips, not three panels side by side. The log's chip counts warnings and above and turns red on an error, and the header counts failures, so neither is missed from another view.
- **Foreman cards** open and close; a direct Run's one foreman starts open. An open card's body is one line-drawn widget, so its cost is the rows in view and not the workers.
- **Points:** in the same margin layout, failed first, then running, waiting (one line), done; a chosen one opens its record or its tasks' logs (`l`).
- **Log:** the criticality is chosen there.
- **Density:** `compact` a line a point; `normal` as drawn; `full` adds the worker, its memory and each number's method.
- **Unheard, lost, pending** keep today's words. An ended Run shows its last view and its verdict, with the actions it has on Runs.
- **No Run chosen:** the live ones to pick from, not an empty page.
- **Under 110 columns** a tool's row drops its counts and keeps phase, bar, share and rate. **Under 30 rows** the header is three lines.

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
