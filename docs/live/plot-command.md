---
id: live-plot-command
summary: heimdall plot --no-stats draws and measures nothing; one drawing of a Run at a time; [plot] make_report
affects: plot-stage, commands, live-runs
---

**Now holds:** `heimdall plot <Run> --no-stats` draws every page and measures nothing: `statistics/` is left byte for byte, and one line a set says how old its numbers are, `stats: kept as measured <YYYY-MM-DD HH:MM> (--no-stats)` from its `statistics.csv`'s time (the set named when there are several), or `stats: none measured yet`. A page's `legend_metric` still shows its number, from Paint's ranges pass. Metric figures are not drawn, and one line names them as kept: `plot: metric figures kept as drawn (--no-stats): <names>`. `--style-sync --replot` takes it too. With `--stats-only` it is refused ("--no-stats and --stats-only ask for opposite things"). It is not a preference: `[heimdall.plot] no-stats` is refused, naming `[errand] stats = false`.

*One drawing of a Run at a time.* Every drawing and measuring of `heimdall plot` (its pages, `--stats-only`, `--style-sync --replot`, `--across`) and a run's plot stage takes the Run folder's drawing lock (`cli.drawing`): a kernel lock (`flock`) on `.drawing.lock` there, the across folder's for `--across`. A second drawing of the same Run is refused at once: `results/<A>/<E>/<R> is being drawn by [N] (pid P)`, hint `heimdall watch N follows it`, or `by pid P`, hint `heimdall stop --pid P`, when the holder is no live run's worker. The file holds one JSON line naming the last holder (`pid`, `run`, `since`); the lock ends with its process, so a crash leaves nothing to clean. `--plan` and `heimdall rank` take no lock. On a file system where `flock` is local to a node (Lustre mounted with `localflock`, old NFS), the lock holds on one node only.

**No longer holds:** a drawing by `heimdall plot` always measures what `[stats]` asks; two drawings of one Run may run at once.

**Decisions:**
- **V311** `--no-stats` is refused with `--stats-only` and allowed with `--plan`, `--across`, `--sets` and `--style-sync --replot`.
- **V312** Under `--no-stats`, metric figures are not drawn: they are built from Paint's per-page numbers and written under `statistics/<set>/figures/`, which `--no-stats` leaves as it is.
- **V313** The age of a set's numbers is its `statistics.csv`'s modification time, said once a set after the drawing.
- **V314** The lock is taken once, in the command, around the drawing (and its report), never inside `plot.draw`, which measures within itself; a drawing nested in one of the same folder by this process is the same drawing.

**Stable pages need:** [plot-stage](../stable/internals/plot-stage.md): `--no-stats`; [commands](../reference/commands.md) is generated.
