# 04 · Functional spec

## P1 · The profile report

A file in this folder, `Profile.md`, written by the session that runs it. It holds:

1. **The Run:** its size as points × pages × sets × curves, and the machine's load while it ran. Not its name: it is a real study's.
2. **Wall time by stage:** Paint's pass; reading `stats.json`; the metric functions; the ranking; the bar graphs; the summary (PDF, PNG, HTML); writing the CSVs. Each is a number in seconds, and its share of the total.
3. **The top 40 functions** by cumulative time (cProfile), and their call counts.
4. **Each suspect, H1–H9 of the audit,** marked confirmed, refuted or not measured, with its numbers and `file:line`.
5. **The two numbers the store needs:** the metric functions' share of the time, and the share of (page, curve) pairs whose measured bins are equal in two or more sets.
6. **The fixes, ranked by measured saving,** each with how sure that is. Nothing is fixed.

## P2 · Skipping what has not changed · closed 2.2

```
heimdall plot <A>/<E>/<R>          # after changing only a colour or a title
plot (root):  120 of 120 page(s) drawn
stats:        unchanged since 2026-11-12 14:03 (the pages' numbers, [stats] and [ranking] are the same): kept
```

| What changed since the last measurement | Measured again? |
|---|---|
| a colour, a title, a legend's place, `x_range` or `y_range` (these only show) | no |
| a member's YODA (a point rerun) | yes |
| a page's pool: a curve added or removed, `void_empty`, `min_entries`, `auto_range`, `normalise`, the reference | yes, because what Paint measured changed |
| `[stats]` or `[ranking]` | yes |
| the formats (`[plot] formats`) | yes: the bar graphs are made again |
| Heimdall's statistics code | yes |
| nothing, but `--restat` | yes |
| `--stats-only` | always measures |

- The skip is per set: a set whose inputs changed is measured, and the others are kept.
- `--no-stats` (03) and a skip both keep the files. Only the line differs: `kept as measured <when> (--no-stats)` against `unchanged since <when>: kept`.
