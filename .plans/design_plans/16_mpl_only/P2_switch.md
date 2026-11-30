# P2 · mpl and the statistics on the engine

**Why in this order:** the readers switch first while Paint still runs beside them, so every step can be compared against Paint's own output on the same pages. P3 deletes only what P2 has left unused.

**Verified when:**
- `PYT tests/runner tests/integration -m 'not slow'` passes with Paint still built.
- The fixture work dir's mpl pages equal P0.5's hashes.
- The copy, redrawn and re-measured: each mpl page matches P0.4's hash (but `best` pages, listed), and `statistics.csv` and `statistics.json`'s numbers match the old to 1e-12, with the same ranks.

## Steps

Moved to [round 23](../../implementation/23_engine/P2_switch.md) on 2026-11-30, which owns them now.
