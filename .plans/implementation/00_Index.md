# Implementation rounds

Stage 3 of [work](../../docs/rules/work.md): one folder a round, each from its [design plan](../design_plans/), planned 2026-11-14 against `e6c695a`. Approved 2026-11-14: every design plan, this order, and each round's own questions. Implemented 2026-11-14 to 2026-11-15 in this order, every round but 10 (shelved); each waits for review (stage 4).

## Order

Each row's rounds wait for the rows above them, unless "needs" says less.

| # | Round | Needs | What it builds |
|---|---|---|---|
| 1 | [01 run references](01_run_references/00_Plan.md) | none | one resolver for `ID\|N`; `watch` stops; `queued_to = false` |
| 2 | [02 scoring](02_scoring/00_Plan.md) | none | Target Zero; `Metric.floor`; one glyph owner; `trim_min`; key metrics |
| 3 | [03a plot command](03a_plot_command/00_Plan.md) | none | `--no-stats`; the plot lock; `make_report` |
| 4 | [09 points library](09_points_library/00_Plan.md) | none | the library on by default; an existing Run's own folders kept |
| 5 | [11a auto serial](11a_auto_serial/00_Plan.md) | 02, 09 | the baseline; the Run's `config/` record; `serials.choose`; `records upgrade` |
| 6 | [12 phases](12_phases/00_Plan.md) | 11a | configuration, then execution |
| 7 | [11b auto serial](11b_auto_serial/00_Plan.md) | 11a, 12 | the question; readers by baseline; `clean` |
| 8 | [03b plot jobs](03b_plot_jobs/00_Plan.md) | 01, 03a, 12 | the step reporter; a plot job |
| 9 | [04 stats efficiency](04_stats_efficiency/00_Plan.md) | none | the profile; skipping unchanged statistics |
| 10 | [05a summary by LaTeX](05a_summary_latex/00_Plan.md) | 04's 1.4 | `document.py`; the summary's PDF; density; `paper.py` deleted |
| 11 | [05b document wording](05b_document_wording/00_Plan.md) | 02, 05a | the wording; display maths; the report's bugs; the fallback |
| 12 | [06 sets paging](06_sets_paging/00_Plan.md) | none | derived axes; `where`; a list of `pages`; short figures inline |
| 13 | [07 labels and fills](07_labels_fills/00_Plan.md) | none | alphas; `fill`; `fill_between`; seven title slots (Paint rebuilt) |
| 14 | [08 config defaults](08_config_defaults/00_Plan.md) | 05a, 05b | presets; an errand's name from its configurations |
| 15 | [10 no daemon](10_daemon/00_Plan.md) | none | shelved 2026-11-15 after its measurements (the developer): an idea for another day |

Rounds 04, 06, 07 and 10 need nothing above them and may move earlier; two rounds never run at once (each runs the suite, and one pytest session runs at a time).
