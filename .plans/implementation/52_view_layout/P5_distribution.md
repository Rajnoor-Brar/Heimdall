# P5 · Distribution

## P5.1 Two looks and wider panels · S
- **Acceptance:** `[distribution] look = "mpl"` (filled steps at a light alpha over their outline, a light grid, ticks out) or `"root"` (ROOT's histogram: hollow steps, ticks inside on all four sides, no grid, a statistics box with entries, mean and RMS in the upper right); thresholds dashed in muted ink with their names; panels at `distribution.aspect` (1.6 wide to 1 tall), `distribution.columns` (3) across; a panel's title the metric's label.
- **Check:** view tests (each look's artists); drawn in both looks (R4).

## Log
- 2026-12-08 built: steps `look` (mpl filled + grid + ticks out; root hollow, ticks in all round, Entries/Mean/RMS box, 40% headroom), `threshold_names` written at each line's foot (lower left, higher right), facets `columns` and `aspect`, a panel titled by title_of (else symbol). Drawn p5a, p5b.
