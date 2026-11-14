---
id: live-plot-command
summary: heimdall plot --no-stats draws and measures nothing; one drawing of a Run at a time; [plot] make_report
affects: plot-stage, commands, live-runs
---

**Now holds:** `heimdall plot <Run> --no-stats` draws every page and measures nothing: `statistics/` is left byte for byte, and one line a set says how old its numbers are, `stats: kept as measured <YYYY-MM-DD HH:MM> (--no-stats)` from its `statistics.csv`'s time (the set named when there are several), or `stats: none measured yet`. A page's `legend_metric` still shows its number, from Paint's ranges pass. Metric figures are not drawn, and one line names them as kept: `plot: metric figures kept as drawn (--no-stats): <names>`. `--style-sync --replot` takes it too. With `--stats-only` it is refused ("--no-stats and --stats-only ask for opposite things"). It is not a preference: `[heimdall.plot] no-stats` is refused, naming `[errand] stats = false`.

**No longer holds:** a drawing by `heimdall plot` always measures what `[stats]` asks.

**Decisions:**
- **V311** `--no-stats` is refused with `--stats-only` and allowed with `--plan`, `--across`, `--sets` and `--style-sync --replot`.
- **V312** Under `--no-stats`, metric figures are not drawn: they are built from Paint's per-page numbers and written under `statistics/<set>/figures/`, which `--no-stats` leaves as it is.
- **V313** The age of a set's numbers is its `statistics.csv`'s modification time, said once a set after the drawing.

**Stable pages need:** [plot-stage](../stable/internals/plot-stage.md): `--no-stats`; [commands](../reference/commands.md) is generated.
