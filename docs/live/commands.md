---
id: live-commands
summary: the commands' names and views: the groups gone, draw, show and library, the aliases, the view flags, the jobs
affects: everyday, app, plots, housekeeping, outputs, sites, watching
---

# The commands' names and views

**Now holds:**
- `heimdall [-p|-d|-c] <command> [its own words]`. `core.cli.groups` holds the names: `SECTIONS`, the help's sections, which are the console's pages (`test_groups` holds the two together); `GROUPS`, which is `library` and its six actions; `ALIASES`; and `OLD`, each old name and what it is now.
- **A view flag** (`-p`/`--p`/`--plain`, `-d`/`--d`/`--dashboard`, `-c`/`--c`/`--console`) counts only right after `heimdall` (`groups.view_of`); later the letters are the command's. A long one later is refused, naming the order, except after `--`. `core.cli.view` keeps what was asked, and says which view a command shows: off a terminal, plain, unless `-d` was asked for by name.
- `heimdall` alone opens the console on a terminal. Off one, or after `-p` or `-d` alone, it prints the help.
- **Aliases** have a parser of their own, for their help and completion, and are read as the command they stand for (`runs.aliased`, `run.planned_argv`): `plan` is `run --plan` (or `--why`, `--show-config`); `stop`, `pause`, `resume`, `cancel` and `watch` are `runs`' `-s`, `-p`, `-r`, `-c`, `-w`. What a launch records of its command line is the command, never the alias or the view.
- **`draw`** draws a plot document's stages: `-p` plots, `-s` stats, `-r` report, or `--stages`; none named, the plots. `-s` alone draws no page, and refuses what is only for pages. `report` stays the command for recipes and several Runs.
- **A stage is written `plots`** in `--stages` and `[errand] stages`; `plot` is read as the same. Inside, the stage and its task are still `plot`.
- **`show`** goes by its target: none or `<A>`, the errands and their configurations; `<A>/<E>`, its configurations and their points, the default one (or the one named; `--all`: every one) planned and counted by state, the others by their number of points alone; `<A>/<E>/<R>[/POINT[/TOOL]]`, the record. `--each` gives a line a point.
- **`check`** (`core.cli.check`) plans the configurations in up to 8 processes when they hold 1,000 points or more. An `events` list is one table at several counts: its smallest count is planned, the others' points and shards counted. Of a split's shards, two a point are planned; `run` plans them all.
- **A long action is a job** (`core.offices.jobs`; `core.cli.jobs` starts and follows one): `draw`, `report`, `build`, `reproduce` and the library's `verify`, `adopt --yes`, `archive` and `reinstate`, when their view is the console or the dashboard. `archive` and `reinstate` show what they would do and ask in the terminal first. The job is `heimdall --plain <the same words>` in a session of its own, its folder `<work>/.cache/jobs/<command>-<n>/`: `job.json`, `output.log`, `steps.jsonl`, `end.json`. Its stages write their counts through `plots.progress.BUS`, which every `Reporter` speaks to when it has no bus of its own.
- **Its state** is read, never told: `end.json`, else whether its process is there, by pid and start time (`processes.alive`). Gone without `end.json`, it is `lost`. A job begun on another machine cannot be looked at: it is `running` until its end is written, or it has written nothing for a day.
- `watch`, `stop`, `runs` and `log` take a job's name (`draw-3`). `pause`, `resume` and `cancel` refuse it. `watch` alone follows what began last, a Run or a job.
- **The dashboards** (`core.ui.printers.dash`): `runs`, `show`, `library list` and `watch` have their own; `where`, `tools`, `explain`, `diff`, `rank` and `check` have their lines put in a panel (`commands.PANELED`). `log`, `docs` and `context` stay lines: they are read or copied as text. A Run's lines come from `core.ui.run_lines`, which the console's Watch page draws too.
- **Defaults on a terminal:** what tells, the dashboard; `watch`, a dashboard until the end; `run` and the long actions, the console. `-c` with any other command opens the console with that command's form filled in (`core.cli.app.form_of`), and runs it when it only tells.
- **The console** has a Jobs page and one Library page (`core.offices.libraries`: points, size, unused, last verified). When a library was last verified is noted in `<work>/.cache/library/<A>.json`.
- `library` alone is `library list`. `site` alone is `site test`, which tries every site.

**No longer holds:** the groups `utils`, `u-res`, `u-rec`, `u-lib` and `u-env`; the commands `plot`, `stats`, `status`, `ls` and `sites`; `--plain` anywhere on the line, and `runs --plain`. Each is refused, naming its new spelling. `[heimdall.plot]` in an errand file is `[heimdall.draw]`.

**Decisions:**
- **V750** The names are the developer's (2026-12-23): commands stand alone, grouped only in the help and the console; V487's groups are gone. An old name is refused and never run, as every breaking form is.
- **V751** `plot` as a stage's name keeps being read, in files and on the line: a study's files need no rewrite for a word.
- **V752** `show <A>/<E>` plans one configuration, since planning is what costs (about 2.6 ms a point). The others' points are counted from their quantities alone.
- **V753** What `check` leaves out differs from what it plans by the event count or the seed alone, which no rule it applies reads (a real study: from over 400 s to 27 s, the same words). It has processes of its own, not the drawing pool's: they plan and draw nothing.
- **V754** A job is a process and a folder of files, not a service: nothing has to be running for one to be followed, and a follower that dies takes nothing with it. The staff keep to Runs.
- **V755** Plain, a long action stays in the foreground: a script waits for it and has its exit code, and Ctrl-C ends it, as before.
- **V756** `watch` is a dashboard by default, and the long actions open the console, as the developer asked (2026-12-23). A job that ends within 3 s opens nothing.
- **V757** The library is one page, with a key an action, in place of six forms.
- **V762** The letters stay beside the words (the developer, 2026-12-23): `runs -s`, `-p`, `-r` and `-c` are supported as `stop`, `pause`, `resume` and `cancel` are, and `-ss` is `stop --force`. V622, which had only the letters, no longer holds.

**Stable pages need:** `watching` (V622), `architecture` and `run` (V487, V411), `housekeeping` (the library), `internals/views` (the dashboards, the jobs).
