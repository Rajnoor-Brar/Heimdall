---
id: everyday
summary: the everyday commands and what to write for the common needs, on one page
code: framework/core/cli/commands.py, framework/core/cli/parse.py
---

# Every day

```bash
gjallarhorn Study                       # the environment, and cd to the work dir titled Study, from anywhere
heimdall utils build                          # the work dir's Rivet analyses and module programs
heimdall utils check                          # every config: validated, every point planned; nothing run
heimdall run Demo/jets pdf --plan       # the plan: cards, argv, connections
heimdall run Demo/jets pdf              # run what is not complete, then draw
heimdall run Demo/jets pdf -D errand.events=50000 --points 2   # for this job only
heimdall status Demo/jets               # each point: complete, stale, running, incomplete, to run
heimdall plot Demo/jets/01_pdf          # redraw a Run from what is on disk
heimdall u-res rank Demo/jets/01_pdf          # the points ranked from the Run's statistics; nothing drawn
heimdall runs -w                          # follow a job (d detaches, p pauses, q stops)
heimdall runs                           # current jobs on this machine, as [1], [2], …
heimdall run Demo/jets pdf --with slurm   # as Slurm jobs, on a login node: heimdall runs follows them
heimdall run Demo/jets pdf --on hpc     # in this work dir's twin on a site; heimdall retrieve hpc fetches it
heimdall utils explain errand.events          # any key, table, tool option, style key, stack setting
heimdall help run                       # any command
```

Every command: [commands](../../reference/commands.md).

## The commands' shape

- **Groups.** The top level holds `run`, `runs`, `status`, `plot`, `show`, `log`, the sites' `site`, `retrieve` and `unify`, `help`, `docs`, `bifrost` and the shell's `cd`, `refresh`, `quit`. The rest is in five groups: `utils` (the work dir and its files), `u-res` (statistics, rankings, reports, overlays), `u-rec` (diff, mark, reproduce, clean), `u-lib` (the points library, archives) and `u-env` (the stack, images). `heimdall help <group>` lists one. A moved command's old bare name is refused, naming its new one: `stats` at the top level says `heimdall u-res stats`.

- **Targets:** `CONFIG` an errand file (`run`, `check`, `clean`; `status` takes `CONFIG|AER`); `AER` one Run (`diff`, `mark`, and `show` and `log` as `AER[/POINT[/TOOL]]`); `AE|AER` either (`plot`, `stats`, `report`, `rank`), and `<A>/<E>/across` the errand's own document and statistics; `JOB` a job. [Glossary](../design/glossary.md): AE, AER.
- **`-D KEY=VALUE`** (`--define`) overrides one value for this command, in the file's names (`-D errand.events=100`), repeatable, on `run`, `status`, `clean` and `check`. A Run's snapshot keeps the overrides it ran with; `reproduce`, a queued run and a Slurm job are handed them.
- **`--plan` is the one look** and writes nothing: on `run`, `plot`, `stats`, `report`, `clean`, `library`, `run --with slurm` (the scripts, sbatch lines and the mix) and `build` (`make -n`). A Run with no plot document is said, `plot: would write …`, and left out of the plan. **`--yes` is the one confirm**, on `clean`, `library`, `setup` and `bifrost`.
- **`--keep WHAT`**: each command its own words, `logs`, `journal`, `work`, `cache` on `run`, `cache` and `style` on `plot`, `cache` on `stats`; another's word is refused (`--keep style is plot's`).
- **`--points SEL`** filters: the points `run` runs, the members every set of `plot` draws. **`--sets NAMES`** on `plot`, `stats` and `rank`. **`--plain`** anywhere: plain lines, no live view, no colour, no links.
- **`--json`** on `status`, `runs`, `ls`, `library list`, `tools` and `stack status`: one object a row, keyed by the columns, a number that is not finite null. `show`, `diff` and `rank` keep their own.
- **The machine's commands** live under their nouns: `heimdall u-env stack doctor [--quick] [--record] [--matrix]`, `heimdall u-env stack status`, and `heimdall utils build [--framework] GOAL…`. A work dir's `heimdall utils build` first says what it makes (`build: 3 module program(s) and 2 Rivet plugin(s), make -j 6; …`), then make's own lines.
- **A sweep of runs** (`[errand].sweep_runs`) on a terminal, or with `--detach`, is a queue: a job, an entry in `heimdall runs` and a log a configuration, each started when the one before ends. With `--plain`, a pipe, cron, a Slurm job or `HEIMDALL_DETACH=never` it is one process, one job and one entry, its configurations in turn (`heimdall run --help`).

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
