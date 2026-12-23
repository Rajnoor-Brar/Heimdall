---
id: everyday
summary: the everyday commands and what to write for the common needs, on one page
code: framework/core/cli/commands.py, framework/core/cli/parse.py
---

# Every day

```bash
gjallarhorn Study                       # the environment, and cd to the work dir titled Study, from anywhere
heimdall build                          # the work dir's Rivet analyses and module programs
heimdall check                          # every config: validated, every point planned; nothing run
heimdall plan Demo/jets pdf             # the plan: cards, argv, connections
heimdall run Demo/jets pdf              # run what is not complete, then draw
heimdall run Demo/jets pdf -D errand.events=50000 --points 2   # this time only
heimdall show Demo/jets                 # its configurations, and their points: done, stale, failed, to run
heimdall draw Demo/jets/01_pdf          # redraw a Run from what is on disk; -s measures it, -r reports
heimdall rank Demo/jets/01_pdf          # the points ranked from the Run's statistics; nothing drawn
heimdall                                # the console: choose, plan, launch and follow Runs
heimdall runs                           # the Runs this machine knows, and their state
heimdall watch                          # follow what began last, a Run or a job
heimdall stop Demo/jets/01_pdf          # stop one; a drawing by its name, draw-3
heimdall run Demo/jets pdf --with slurm   # as Slurm jobs, on a login node: heimdall runs follows them
heimdall retrieve hpc                   # the Runs a site has, fetched
heimdall explain errand.events          # any key, table, tool option, style key, stack setting
heimdall help run                       # any command
```

Every command: [commands](../../reference/commands.md).

## The commands' shape

- **`heimdall [view] <command> [its own words]`.** Every command stands alone; `heimdall help` lists them by the console's pages, and `heimdall help <command>` says one in full. An old name is refused, naming its new one.
- **The view** stands right after `heimdall`: `-p` (`--plain`) plain lines, `-d` (`--dashboard`) a panel in the terminal, `-c` (`--console`) the console. After the command, `-p` is the command's own (`runs -p` pauses, `draw -p` draws the pages). Off a terminal, every command is plain. `[heimdall] plain = true` in an errand file asks for it always.
- **Left out, the view is the command's own:** what tells prints a panel; `watch` keeps one up to date until the end; `run`, `draw`, `report`, `build` and the library's long actions open the console on what they began, and [go on without it](../guide/watching.md#a-long-action-its-job).
- **Aliases:** `plan` is `run --plan`; `stop`, `pause`, `resume`, `cancel` and `watch` are `runs -s`, `-p`, `-r`, `-c` and `-w`.
- **Targets:** `CONFIG` an errand file (`run`, `check`, `clean`); `AER` one Run (`diff`, `mark`, and `log` as `AER[/POINT[/TOOL]]`); `AE|AER` either (`draw`, `report`, `rank`), and `<A>/<E>/across` the errand's own document and statistics. `show` takes each: nothing (the errands), `A`, `AE` (its configurations and their points), `AER[/POINT[/TOOL]]`. [Glossary](../design/glossary.md): AE, AER.
- **`-D KEY=VALUE`** (`--define`) overrides one value for this command, in the file's names (`-D errand.events=100`), repeatable, on `run`, `show`, `clean` and `check`. A Run's snapshot keeps the overrides it ran with; `reproduce` and a Slurm job are handed them.
- **`--plan` is the one look** and writes nothing: on `run`, `draw`, `report`, `clean`, `library archive` and `reinstate`, `run --with slurm` (the scripts, sbatch lines and the mix) and `build` (`make -n`). A Run with no plot document is said, `plot: would write …`, and left out of the plan. **`--yes` is the one confirm**, on `clean`, `library`, `setup` and `bifrost`.
- **`--keep WHAT`**: each command its own words, `logs`, `journal`, `work`, `cache` on `run`, `cache` and `style` on `draw`; another's word is refused (`--keep style is draw's`).
- **`--points SEL`** filters: the points `run` runs, the members every set of `draw` draws. **`--sets NAMES`** on `draw` and `rank`.
- **`--json`** on `show`, `runs`, `library list`, `tools` and `stack status`: one object a row, keyed by the columns, a number that is not finite null. A Run's `show`, `diff` and `rank` keep their own.
- **The machine's commands** live under their nouns: `heimdall stack doctor [--quick] [--record] [--matrix]`, `heimdall stack status`, and `heimdall build [--framework] GOAL…`. A work dir's `heimdall build` first says what it makes (`build: 3 module program(s) and 2 Rivet plugin(s), make -j 6; …`), then make's own lines.
- **A sweep of runs** (`[errand] sweep_runs`) is a Run a configuration, all planned first, then one after another; one that fails lets the next start. `--detach` leaves them to a process of their own.

## What to write

| To | Write | See |
|---|---|---|
| two things as a grid; chosen rows | `points = { energies = "all", pdf = "all" }`; `points = [{ pdf = "a", alphas = "x" }, …]` | [sweeps](../guide/sweeps.md) |
| a page per value of one | `plot_points = ["energies"]` | [plots](../guide/plots.md) |
| a value no tool knows by name | `to = { pythia = "MultipartonInteractions:pT0Ref" }` | [sweeps](../guide/sweeps.md) |
| a Rivet option | `to = { "rivet/photo_eic" = "R" }` | [sweeps](../guide/sweeps.md) |
| seed replicas, merged into one curve | `to = { "pythia/seed" = true }`, `combine = { replica = "append" }` | [scale](../guide/scale.md) |
| several event counts | `events = [100_000, 1_000_000]` in a configuration | [scale](../guide/scale.md) |
| your own program | `uses = "module"` or `uses = "exec"` | [programs](../guide/programs.md) |
| start from another file | `[file] import = ["validation"]` | [errand-file](../guide/errand-file.md) |
| a fixed folder number | `serial = 3` | [paths](../guide/paths.md) |

A whole file: [errand-file](../guide/errand-file.md). When something fails: [failures](../guide/failures.md).
