# The report's defects (step 6.1)

Read at `bc342e6`, 2026-11-15. Three reports, built into `~/Himinbjorg/forge/scratch/05b/` (never in a work dir):

- **the fixture:** `test_the_default_report`'s Run, `fixture/report/`, 9 pages;
- **a real study's Run 1:** 96 points, `run1/report/`, 151 pages;
- **a real study's Run 2:** 120 points, `run2/report/`, 147 pages, built without its tools section (its copy holds no point records; see Implementation_Notes).

How each was read: every page at 80 dpi (`pdftoppm -r 80`, `<run>/pages/`), looked at in sheets of three (the fixture's and Run 1's every page; Run 2's front, record, leaderboard, marginals and a category section, the rest being Run 1's layout over other numbers); each `.tex` typeset again for its log (`<run>/tex/report.log`); `index.html` at 600 and 1600 px in a browser, with a script measuring what passes the page's width. Crops are in `crops/` (R4), at 80 dpi.

Overfull boxes over 5 pt: fixture 0; Run 1 605; Run 2 577. Missing characters: 0 in every log (pdfTeX writes a `?` for Χ without logging it: D4).

## Defects

| # | Report, page | Crop | What is wrong | Cause | Fix proposed |
|---|---|---|---|---|---|
| D1 | all; Run 1 p. 9 | `D1-run1-p9-record.png` | "How points are ranked" runs a choice into the next where its note ends with no period: "…not named in [ranking].metrics mean_bin_ratio: computed…"; "cells: flat (table). the 2 page cells…" ends with none. Same in `index.html`. | `report._method` joins a stage's sentences with `" "` (`report.py:1805`); `Method.line` (`stats/ranking.py:450`) leaves a note's end as it is | end each line with a period in `_method` when it has none |
| D2 | all; Run 1 p. 9, p. 12 | `D2-run1-p9-flag.png` | `--<flag>` in the sources line and "heimdall rank --json" under each leaderboard print as "–<flag>", "–json": TeX's `--` ligature, an en dash | `layout.tex` escapes specials but not `--` (`layout.py:29-40`) | write `-{}-` for `--` in `layout.tex` |
| D3 | fixture p. 4 | `D3-fixture-p4-leaderboard.png` | The leaderboard shows ranks 3 and 4 alone: the points of one beam cell (18x275); the 27x920 points, ranks 1 and 2, are missing | `bars._shown_points` keys `cell_of` by point name alone (`bars.py:559`): two cells hold points of one name, the later row wins | match on `(point, cell)` pairs |
| D4 | all; Run 1 p. 8 | `D4-run1-p8-chi.png` | The metrics list opens "?² significance": the label χ² is capitalised to Greek capital Χ, which the PDF's font has not; the HTML shows "Χ²", a different letter | `report._sentence` upper-cases a sentence's first character, whatever it is (`report.py:1739-1740`) | upper-case an ASCII letter only |
| D5 | all; Run 1 p. 12, 28, 32, 36 | `D5-run1-p12-heading.png` | A statistics part's heading and its first table's title say the same: "Leaderboard" over "Leaderboard¹", "Statistical compatibility" over "Statistical compatibility" | `typeset` heads a section with its title (`typeset.py:439`), and the section's one table has the same title | leave out the section heading when it equals its first item's title |
| D6 | Run 1 p. 11, Run 2 p. 5 | `D6-run1-p11-effect.png` | In the effect formula the bars of ℓ̄ are drawn through the letters, as if struck out | `\bar\ell` in `EFFECT_FORMULA` (`stats/ranking.py:586`): the sans math font's accent sits over ℓ's stem | `\overline{\ell}` |
| D7 | Run 1 p. 17, 20, 26; Run 2 p. 21 | `D7-run1-p17-sigmaref.png` | Under every table, "Made by" prints "(σ/σ_ref)²" with a literal underscore; the method section sets it as maths | `typeset.text` escapes a line with `tex` alone (`typeset.py:385-387`); `prose` (`:399`), which sets `σ_ref`, `y_ref`, `Δx` as maths, is not called | `typeset.text` sets its lines through `prose` |
| D8 | Run 1 p. 128-151, Run 2 p. 123-147 | `D8-run1-p128-header.png` | A table a page: "Poisson", "precision-shrunk", "roughness", "(decades)" pass their 24 bp columns and run into the next ("roughnesslargest"); 576 of each report's Overfull boxes | `typeset.bars` heads each column with the statistic's name in a `p{}` cell (`typeset.py:517`); TeX never hyphenates a cell's first word | `\hspace{0pt}` before each header's name, so its first word may hyphenate |
| D9 | Run 1, Run 2 `index.html` at 600 px | (measured) | The Sources table is 772 px (Run 1) and 783 px (Run 2) wide: the whole page scrolls sideways | `.front table` has no overflow rule (`viewer.py:59`); `.text table` has (`:74`) | `display:block; overflow-x:auto` on `.front table` |
| D10 | Run 1 p. 19, Run 2 p. 12 | `D10-run2-p12-headline.png` | The marginals' headlines count "24 strata", "60 strata", and the fallback says "no stratum holds two values", where every other place says peer groups (Q5.6) | the headline's string (`stats/ranking.py:1046`) and the floor note's count (`:989`) | "peer groups", "no peer group" |
| D11 | Run 1 p. 15 | `D11-run1-p15-page.png` | A page holds one line: the leaderboard's "Made by" spills its last line, and the next table, too tall for what is left, starts the page after | a "Made by" is a paragraph a line, so no widow rule binds its last; the next table's `\hdKeep` then breaks the page | not fixed here: Implementation_Issues |
| D12 | Run 1 p. 2-7 | `D12-run1-p2-varied.png` | "What varied, point by point": `MultipartonInteractions:pT0Ref` runs over `TimeShower:QEDshowerByL` (05a's open issue); `LHAPDF6:MSTW2008lo68cl` passes its column by 8 pt in 24 rows | the header and cells are `\texttt` names in `p{}` columns, with no break point (`report.py:1984-1985`) | allow a break after each `:` (`\allowbreak`) in a key and a value |
| D13 | all `index.html` | (measured) | The method section's formulas are plain paragraphs: `p.formula` has no rule in the report's page, as it has in the summary's | `viewer.py`'s style (`:59-74`) has no `p.formula`; `webpage.py:71` has it | the same rule in `viewer.py` |
| D14 | Run 1 p. 1, Run 2 p. 1 | `D14-run1-p1-subtitle.png` | The front page's subtitle passes the margin by 50 pt (`report.tex:162`): its analysis and configuration names, joined by underscores, have no break point | `report.py:1845` escapes the subtitle with `tex` alone | `_breakable` the subtitle, as the source paths are |

Found and left to Implementation_Issues (Assumption 3, beyond the renderers): the registry's notes write `e^0.6` and `^¼` with a literal caret (`stats/metrics.py:682, 692`, and the L4 note).

## Design P6's classes

| Class | Found |
|---|---|
| Overfull tables, text into the margin | yes: D8, D12, D14; in HTML, D9 |
| A figure split from its caption | no: every title kept with its table or grid; the near case is D11 |
| Wrong column counts for odd panel numbers | no: 3 panels set 2 + 1, 5 set 2 + 3, in two columns |
| Missing glyphs (→, ≈, ×, ±, →0) | these all render; a missing one found: Χ (D4) |
| Underscores or `$` escaping wrongly | yes: D7 (`σ_ref`); the registry's carets (Issues) |
| Long point names in headers | yes: D12 (tools); statistic names, D8 |
| An empty section left with its title | no (the HTML's sections each hold more than a heading; the PDF's each a table or grid) |
| Colour boxes behind text in xcolor tables | no: shaded cells' text reads on every shade, white on the darkest |

## After

Each fix's commit adds its after crop or measure here.

- **D1** 42bd7fd · the fixture's record now reads "…against the same reference." and every paragraph of "How points are ranked" ends its sentence; `test_the_default_report…` asserts both (on `2b91745`: failed).
- **D2** 2137ac5 · `layout.tex("heimdall rank --json")` is `heimdall rank -{}-json`, two hyphens in the PDF; `test_text_is_escaped…` (on `42bd7fd`: failed).
- **D3** ae195fa · a point is its name in its cell: with one point name in 38 cells, the leaderboard holds all 76 points; `test_the_leaderboard_holds_every_cell_s_points…` (on `2137ac5`: 2 rows of 76).
- **D4** 7166614 · a sentence upper-cases a Latin first letter alone: the metrics list opens "χ² significance (σ)"; `test_a_sentence_upper_cases…` (on `ae195fa`: `Χ²`).
- **D5** 75bef8f · a section whose first item has its title is not headed again in the PDF: "Leaderboard" once; `test_a_section_titled_as_its_first_table…` (on `7166614`: the heading there). The web page keeps its `h2`: the contents link to it.
- **D6** e3df0d5 · the effect formula's means are `\overline{\ell}`; `crops/D6-after-bar-vs-overline.png` sets `\bar\ell` (struck) beside `\overline{\ell}` (clear) in the report's fonts; `test_the_choices_with_a_formula…` holds no `\bar` (on `75bef8f`: failed).
- **D7** e0959f4 · a text line (a "Made by", the front's record) is set through `prose`, as the method section's paragraphs: `(σ/$\sigma_{\mathrm{ref}}$)²`; `test_a_made_by_sets_the_notes_symbols…` (on `e3df0d5`: `σ\_ref`).
- **D9** 426516f · `.front table` scrolls in itself: at 600 px Run 1's page is 600 px wide, its Sources table 568 px with its own scroll (measured with the rule set in the built page); `test_the_default_report…` asserts the rule (on `e0959f4`: failed).
- **D10** b516d6c · the marginals say peer groups wherever a reader meets the count: the headline (`…, 24 peer groups`; `by level alone: no peer group holds two values`), the marks (`one peer group`, `no peer group holds another value`) and the trim note (`not trimmed: 4 peer groups, …`); the record keeps its key `strata of <q>`. V294, V308 and grand-ranking's column line say so. `test_stats_ranking.py`'s four golden strings changed (on `426516f`: 4 failed).
- **D8** 810518f · a page's table sets its headers at one size, the largest at which the widest word fits (5.5 pt at least), and breaks a name after its hyphen and in its first word: Run 1's 605 Overfull boxes over 5 pt fall to 30 (D12's and D14's), and its 288 left under 1 pt, inside the cells' 5 bp padding. `crops/D8-after-run1-p126.png`; `test_a_page_s_table_sets_its_headers_at_one_size…` (on `b516d6c`: failed).
- **D12** e44c37e · a setting's name and value break after `:`, and a header also between the words of a name (`Multiparton·Interactions:·pT0Ref`): in Run 1's `.tex` so set, no Overfull box is left in the tools tables (32 before). `crops/D12-after-run1-p2.png`; `test_a_setting_s_name_and_value_break…` (on `810518f`: failed). This closes round 05a's issue of the overlapping headers.
- **D13** 420f5ec · the report page's `.text p.formula` is the summary's rule: a formula centred on its own line in a maths face; `test_the_default_report…` asserts it (on `e44c37e`: failed).
- **D14** (this commit) · the front's subtitle breaks after an underscore, and a subtitle and a tagline are set ragged right: in Run 1's `.tex` so set, neither the subtitle (50 pt) nor the "Made by" command (20 pt, a path that fell badly on its line) passes the margin. `crops/D14-after-run1-p1.png`; `test_the_front_s_subtitle_breaks…` (on `420f5ec`: failed).
- **D11** · not fixed: Implementation_Issues.

D1–D8 were seen fixed together in Run 1 rebuilt (`run1/after/`, at D1–D8's code: 147 pages), its pages 8, 9, 11, 12, 16 and 126 read (`crops/after/`); D9, D12–D14 by Run 1's `.tex` and page set with the change.
