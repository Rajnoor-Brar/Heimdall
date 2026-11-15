# Implementation notes

Each decision made off the plan: its date, step, why and where.
- **2026-11-15 · 5.1 · The trim's formula is the code's, not Wording's.** Wording §4 gives `g = ⌊α n⌋ if n ≥ trim_min, else 0`; `means.trim_count` (`means.py:210-212`) is `0` for n ≤ 2, n < trim_min or α = 0, else `max(1, ⌊α n⌋)`. The record says the code's: `g = max(1, ⌊α n⌋) when n ≥ 3, n ≥ trim_min and α > 0; else g = 0`. The trim's own note already said "at least one".
- **2026-11-15 · 5.1 · The summary's test is in `test_statstable.py`,** beside the summary's other `.tex` tests (it calls `write_set` and its page helper), not `test_report_build.py`, which holds the report's.
- **2026-11-15 · 5.1 · A formula is set after its choice's sentence, before the cost's "Worked" line;** in a report, after its stage's paragraph, since the report joins a stage's sentences into one.
- **2026-11-15 · 5.2 · Pages without data are compared with their first curve, not left unscored.** Wording §1 proposes `the other 6 have no data and are not scored`; the code compares each such page with its first curve (`_facts`, `bars.py`: a page with an `is_reference` row; the old line said so). The facts say the code's: `the other 6 have no data, and each is compared with its first curve.`
- **2026-11-15 · 5.2 · Cells that do not each hold every object read `across`,** not `in each of`; no cells, no groups. Wording gives the even case alone.
- **2026-11-15 · 5.2 · The one title has one owner, `bars.METHOD`;** the report keeps its `METHOD_TITLE` (used where the report is planned, before bars is loaded), a test holding them equal.
- **2026-11-15 · 5.3 · The sources' line names the record's own sources.** Wording §2 lists `(config) your [ranking] table`; the record writes `([ranking])`, and also `(set <name>)` and `(--<flag>)` (`ranking.settings_of`, `statstable.py:115`). `ranking.SOURCES` names all six as the record writes them.
- **2026-11-15 · 5.3 · Every shading is a sentence,** not the cost's alone: `linear` and `ratio` read `Shading: …` too, so a subtitle reads alike whatever its rule, and the crossed table's `; bold:` became ` Bold: the best in its row.`
- **2026-11-15 · 5.3 · The legend's words are `bars.POLARITY`, a glyph each,** not `metrics.FORMS`'s name and phrase, which §6 (5.7) rewords for the metric lines; a test holds POLARITY to FORMS's glyphs.
