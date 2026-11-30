---
id: live-drawing
summary: how mpl draws a Run's pages: its pool takes the cores of the process's affinity, capped by [plot] workers
affects: plot-backends, settings-plot
issue: none
---

# Drawing (live)

## Now holds

- **mpl's pool** draws `min(pages, cores of the process's affinity, [plot] workers)` pages at once (`mpl/backend.draw`, `_cores`): under `taskset -c 0-5` at most six, whatever the machine has. `os.cpu_count()` stands in where there is no affinity (macOS). One worker draws in-process.
- **`[plot] workers`** (int, at least 1, default 4) caps it; 0 is refused at `check`, naming the key.

## Decisions

- **V469** mpl's pool is bounded by the process's affinity, not the machine's core count, and by `[plot] workers` (default 4), so a drawing started light stays light (design 16 Q25).

## Stable pages need

- `plot-backends`: the pool's size. `settings-plot`: generated.
