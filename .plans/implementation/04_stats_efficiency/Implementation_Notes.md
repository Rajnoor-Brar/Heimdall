# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-15, 1.1: the Run was chosen from the work dir every run entry names**, not from `workdirs.toml`'s (A2), which lists one work dir without statistics: Q6.1 allows any Run on this machine. Candidates by points × page configs: 120 × 528, 76 × 780, 88 × 475, 72 × 516, 56 × 360, 38 × 408; the first was taken.
- **2026-11-15, 2.1: `stamp_of` takes the formats and a `measured` test** beside the plan's `(pages, errand, set_)`: the formats are the caller's (`plot.formats_of`, which statstable cannot import without a cycle), and a page Paint failed on this time hashes as `None` even if an older `stats.json` lies beside it, so a failure is never stamped as its earlier numbers. The stamp is computed before `write_set`, from the inputs, and written after it only when the set had rows.
- **2026-11-15, 2.2: `--restat` with `--no-stats` is refused** ("ask for opposite things"), as `--stats-only` with `--no-stats` already is; the plan did not say. **A kept set's rows count in `_tables`' return** (read back from its `statistics.csv`), so `--stats-only`'s "no page has numbers" is not said when every set was kept; the step's last line counts the kept sets, and when all were kept it says so and names `--restat`. The stamp's line names the set by its folder when the set has no name.
