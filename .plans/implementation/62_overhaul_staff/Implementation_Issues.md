# Round 62 · Implementation issues

Each finding left open: the command, its output, and what it blocks.

- **I1 · P0a, P0c.** Their tests were partly written after the fix, not run red first on the fixed code. Each is shown to fail on 8ad17371 by its logic (P0a's and P0b's probes are the review's own, proven failing there); P0c's `cpus = 1` test fails on the old constant. Blocks nothing.
- **I2 · P5b. Closed 2026-12-19 by P6e (df2176e2): `run --stages` refuses them.** `heimdall run` naming stats, plot or report is not yet refused at planning (Q3 a): only `heimdall stage` refuses them. The new entry (P6d) owns that refusal.
- **I3 · P5b.** An `Outcome`'s `peak_rss_mb` stays 0: P5c measures a worker's cost and fills it.
- **I4 · P6e.** A14's `[runs]` from machine.toml is not read: `worker.runs_defaults()` reads `schemas/defaults/runs.toml` alone, and the retired keys' Notice `settings.retired` is not written. This PC's machine.toml has no `[runs]`, so nothing differs here yet. It belongs where the settings are merged, by round 63's CLI at the latest.
- **I5 · PM1.** A `-D` on a key of a table that came from an imported file replaces the whole table, where a reader expects one value to change (`config_chain.apply_sets` runs before `_with_imports`). `-D cfgs.<key>.events=5000` turned a two-point configuration into one point named `point`, with no warning. Apply `-D` after imports are merged, or refuse a `-D` whose table exists only in an import. It is the old tree's behaviour; its home is the round that ports config loading (N33).
