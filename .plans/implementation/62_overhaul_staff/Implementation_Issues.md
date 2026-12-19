# Round 62 · Implementation issues

Each finding left open: the command, its output, and what it blocks.

- **I1 · P0a, P0c.** Their tests were partly written after the fix, not run red first on the fixed code. Each is shown to fail on 8ad17371 by its logic (P0a's and P0b's probes are the review's own, proven failing there); P0c's `cpus = 1` test fails on the old constant. Blocks nothing.
- **I2 · P5b.** `heimdall run` naming stats, plot or report is not yet refused at planning (Q3 a): only `heimdall stage` refuses them. The new entry (P6d) owns that refusal.
- **I3 · P5b.** An `Outcome`'s `peak_rss_mb` stays 0: P5c measures a worker's cost and fills it.
