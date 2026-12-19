# Round 61 · Postponed

Each item read and not built here, and why.

- **The plot checks before planning** (`session_plan.py:45`, `:84-86`: `plot_checks.validate`, `check_texts`, `check_plot_from`, `check_figures`). Until `plots/` moves into the new tree (round 64), the new path's planning does not make them, so a `[plot]` typo is refused only by the old path. They join the run command in round 64, called before the graph is built (00_Plan F3).
- **The initiator's steps 7 and 8** (design 01: start the overseer, hand over): round 62, with the overseer (00_Plan F4).
- **`heimdall stage pack`,** the hidden command that runs `core.logging.pack`: round 62, with the worker's internal tasks.
- **`pytest-textual-snapshot`:** round 63, with the app; today it would pull pytest below 9 (Implementation_Notes, P0b).
- **Two copied tests that need modules not yet moved:** the palettes test that draws through `plot`, and the sweeps test that calls `print_plan`. They come back with `plots/` (round 64) and the CLI (round 63).
