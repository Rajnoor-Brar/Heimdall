# P6 · The statistics: bars off, bars faster, items 11–12 (goal 4)

## What the numbers cost today

From I-168's profile (2026-11-15), a copy of a real study's Run: 288 points, 492 pages with statistics, under load.

| Part | Time | What it is |
|---|---|---|
| `--stats-only` | 334–368 s | the whole stats stage |
| `bars.page` | 317 s | the per-page bar graphs (matplotlib: about 11 axes built and cleared a page, about 1500 font lookups) |
| summary | 48 s | its model, its HTML, pdflatex three times, pdftoppm |
| Paint `--ranges-only` | 1.7–2.9 s | the page arithmetic, a subprocess |
| metrics | 0.9–1.2 s | `stats/metrics.py` |
| ranking | 0.1 s | `stats/ranking.py` |

The number crunching is under 1 % of the stage. **The time is in drawing.**

**Who reads the bar images (read 2026-11-30):** nobody but a person. Reports build their bars from `statistics.csv` in TeX (`report_plan.py:653`, `report_place.py:324-331`). The summary's ranking bars are TeX too (`typeset._bar`, `:338`). The plot stage's `--plan` line names `bars/` (`plot.py:371`). So switching the images off breaks no reader.

## § B · `[stats] bars` and `--no-stat-bars`

Moved to [round 22](../../implementation/22_stat_bars/P1_bars_off.md) on 2026-11-30.

## § A, § C

Moved to [round 26](../../implementation/26_stats_speed/P6_statistics.md) on 2026-11-30.
