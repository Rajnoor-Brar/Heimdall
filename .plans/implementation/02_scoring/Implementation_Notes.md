# Implementation notes

Each decision made off the plan: its date, step, why and where.

- 2026-11-14, 1.2 · **A loss, a cost and a level keep ↓ (`[v]`).** R3 gives a lower *metric* ↓0 or ↓ by its floor; the leaderboard's and marginals' loss columns are not metrics, so `bars.LOWER` and `rankcmd`'s `down` stay ↓, which `test_rank_cli.py` and `test_summary_layout.py` pin. Where: `bars.LOWER`, `rankcmd.lines_of`; V306.
- 2026-11-14, 1.2 · **The reading key separates its forms with `; `**, since a name ("Lower the Better · floor 0") holds the ` · ` that separated them. Where: `bars.LEGEND`.
- 2026-11-14, 1.2 · **The sidecar gains `polarity_name`** beside `phrase`, so a reader of `statistics.json` has the shown name without the registry. Where: `stats/table.py`.
