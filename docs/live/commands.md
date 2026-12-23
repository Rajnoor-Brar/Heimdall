---
id: live-commands
summary: the commands' names and views: the groups gone, draw, show and library, the aliases, the view flags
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
- `library` alone is `library list`. `site` alone is `site test`, which tries every site.

**No longer holds:** the groups `utils`, `u-res`, `u-rec`, `u-lib` and `u-env`; the commands `plot`, `stats`, `status`, `ls` and `sites`; `--plain` anywhere on the line, and `runs --plain`. Each is refused, naming its new spelling. `[heimdall.plot]` in an errand file is `[heimdall.draw]`.

**Decisions:**
- **V750** The names are the developer's (2026-12-23): commands stand alone, grouped only in the help and the console; V487's groups are gone. An old name is refused and never run, as every breaking form is.
- **V751** `plot` as a stage's name keeps being read, in files and on the line: a study's files need no rewrite for a word.
- **V752** `show <A>/<E>` plans one configuration, since planning is what costs (about 2.6 ms a point). The others' points are counted from their quantities alone.

- **V753** What `check` leaves out differs from what it plans by the event count or the seed alone, which no rule it applies reads (a real study: from over 400 s to 27 s, the same words). It has processes of its own, not the drawing pool's: they plan and draw nothing.

**Stable pages need:** `architecture` and `run` (V487, V411), `housekeeping` (the library), `watching` (the aliases).
