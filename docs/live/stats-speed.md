---
id: live-stats-speed
summary: the stats stage's bar graphs drawn in a pool
affects: plots-summary, plot-backends
issue: none
---

# The bar graphs faster (live)

## Now holds

- **The bar graphs are drawn in a pool** (round 26 A.1): a set's pages' bar graphs go to a process pool of `min(pages, cores of this process's affinity, [plot] workers)`, as the plot stage's pages do; each is drawn alone, so its bytes are those of a one-process drawing, and the count still moves page by page. On the copy of a real Run (495 bar graphs, PNG and PDF): every file byte-identical, the stats stage 207 s → 144 s (under a load of ~37 from elsewhere).

## Stable pages need

- `plots-summary`: the bar graphs drawn by `[plot] workers` processes.
