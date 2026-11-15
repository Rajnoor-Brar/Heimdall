# Phase 5 · Wording and formulas

Verified when: every "Today" string of [Wording](../../design_plans/05_documents/Wording.md) is gone from the code, its "Proposed" string is in its owner (R2), every formula is display maths in the PDF and plain in the HTML, and the record's test passes.

The common check, for 5.2–5.7: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stats_ranking.py tests/runner/test_rank_cli.py tests/runner/test_report.py tests/runner/test_statstable.py tests/runner/test_summary_layout.py tests/runner/test_stats_registry.py`. Each step's test asserts its own "Proposed" strings, and that `grep -rn` of its "Today" strings in `framework/` is empty.

### Step 5.1 · `formula` in the record (S)
- **Acceptance:** R1. The choices of Wording §4 with a formula carry it; each formula is checked against its code first (the log names the line); the summary's and the report's `.tex` hold `\[ … \]` for each; `summary.html` holds each plain form on its own line.
- **Files:** `framework/stats/ranking.py`, `framework/plot/figures/typeset.py`, `webpage.py`; `tests/runner/test_stats_ranking.py`, `test_report_build.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stats_ranking.py tests/runner/test_report_build.py`
- **Blocked by:** 0.1.

### Step 5.2 · Wording §1, the front matter (S)
- **Files:** `framework/plot/figures/bars.py` (`_front`, `_facts`, `_worked`), `framework/runner/report.py` (the method section's title).
- **Blocked by:** 5.1.

### Step 5.3 · Wording §2, the reading key (XS)
- **Files:** `bars.py` (`LEGEND`, `SHADING`), `framework/stats/ranking.py` (the sources' line).
- **Blocked by:** 5.2.

### Step 5.4 · Wording §3, the headers (S)
- **Acceptance:** also R3, for `heimdall rank`'s terminal.
- **Files:** `bars.py` (`MARGINAL_HEADERS`, the leaderboard's headers), `framework/runner/rankcmd.py`.
- **Blocked by:** 5.3.

### Step 5.5 · Wording §4, the method record (M)
- **Files:** `framework/stats/ranking.py` (each stage's `Choice` notes).
- **Blocked by:** 5.4.

### Step 5.6 · Wording §5, the marginal's line (XS)
- **Files:** `bars.py` (`_marginals`).
- **Blocked by:** 5.5.

### Step 5.7 · Wording §6, the metric lines (S)
- **Acceptance:** also `docs/live/documents.md` gains the wording's rule (each term defined at first use, the order of Wording's preamble) and the one title "How the numbers are made".
- **Files:** `framework/stats/metrics.py` (`note`, `why`, `describe`), `bars.py` (`_category_sections`), `docs/live/documents.md`.
- **Blocked by:** 5.6.

## Log

### 5.1 · 2026-11-15
- **Done:** `Choice.formula` (LaTeX) and `Choice.formula_text` (plain), in `Method.as_dict` when given; `Method.line(c)` a choice's sentence. A `document.Text` line takes a fifth element, `(LaTeX, plain)` or `()`: `bars._front` gives it each choice's; `typeset.text` sets `typeset.display(formula)` (`\[ … \]`) after the line, `webpage._text` a `<p class="formula">` after it. The report's record is `(title, sentence, formula)` a line; "How points are ranked" sets a stage's formulas after its paragraph, in the `.tex` and the web page. `docs/live/documents.md`: the Formulas paragraph, V377.
- **Each formula checked against the code** (lines as of this commit):
  - cost, thresholds: `metrics.py:197` (`z = max(0, (q − g)/(b − g))`, `excess`) and `:203` (`log2(1 + z)`, `cost`). Only on `cost = "thresholds"` (`COST_FORMULAS`); the pool-dependent costs have none.
  - mean in a category: `ranking.py:352` (`√(Σ w c² / Σ w)` over a category's metrics, weight > 0, NaN cost out).
  - mean over categories: `ranking.py:353` (`√(Σ C² / len(categories))`).
  - over_pages: `ranking.py:509` → `_weighted` → `means.evaluate` (`means.py:527`) → `"rms"` is `power_mean` with p = 2 (`means.py:472`), `(Σ w x^p / Σ w)^(1/p)` (`means.py:76`), the page weights `o.weight`. Only when `over_pages` is rms.
  - order (marginals): `ranking.py:908-909` (`ℓ = ln(DELTA + loss)`), the stratum's mean of ℓ (`mean_of`, `ranking.py:937`), E the trimmed mean of the differences.
  - trim: `means.py:210-212` (`trim_count`); Wording's form differs (Implementation_Notes).
- **Tests:** `test_the_choices_with_a_formula_carry_it_in_latex_and_plain` (`test_stats_ranking.py`): the six choices and their plain forms, every `formula` with a `formula_text` and back, the dict, none under `mad` and `linear`. `test_the_default_report_is_a4_and_holds_everything_it_shows` (`test_report_build.py`) gains the report's `\[ C = … \]`, `\[ L = … \]` after `over_pages`, and the web page's plain line. `test_the_summary_sets_the_records_formulas_as_display_maths_and_its_web_page_plain` (`test_statstable.py`): four formulas in `summary.tex`'s record, the PDF made, two plain lines in `summary.html`. All three fail on `9690dd5` (a worktree, the new tests copied in): 3 failed.
- **Checked:** the step's check and the common check's files with `test_report_build.py`: 348 passed. `test_docs.py`: the two baseline failures alone, 609 passed. By eye, the test's summary page 2: each formula centred under its choice, set by pdflatex.

### 5.2 · 2026-11-15
- **Done:** `bars._facts` says each term as met (points, pages, observables (objects), page groups (cells)), and what each curve is compared with, as Wording §1 (two deviations, Implementation_Notes). The record's title is `bars.METHOD`, "How the numbers are made", the report's `METHOD_TITLE` held equal by a test. Live docs: `documents.md` (Wording), `grand-ranking.md` and V295 in `grand-ranking-choices.md` (the title).
- **Today's strings:** `grep -rn "point(s) in\|page(s) measured\|Compared against {\|How these numbers were made" framework/` finds only `post.py:110` (`{count} point(s) incomplete`, not the front's). The report's sources table keeps its column `Compared against`, not Wording's.
- **Tests:** `test_the_facts_say_each_term_as_it_is_met_and_the_pages_without_data` (new: one point, no cells, a page without data; uneven cells), `test_the_facts_come_first…` (the whole facts and the front's titles), `test_the_default_report…` (the one title); `test_plot_stage.py`'s summary test reads the new facts. On `fb03f4f`: 4 failed (the 5.1 test too, its title).
- **Checked:** the common check, 349 passed; `test_plot_stage.py -k summary_is_scored`, 1 passed; `test_docs.py`, the two baseline failures.

### 5.3 · 2026-11-15
- **Done:** `bars.LEGEND` from `bars.POLARITY`; `bars.SHADING` as sentences; `ranking.SOURCES` the record's first line, in the summary and before the report's first stage (`report._method`: a line before any stage is its own paragraph). `documents.md`: the reading key. Three deviations (Implementation_Notes).
- **Today's strings:** `grep -rn "darker is costlier\|lower is better ·\|; bold: the best\|darker is larger"` in `framework/`: none.
- **Tests:** `test_the_sections_come…_the_record` (the sources line first), `test_every_table_has_its_made_by…` (the legend whole, POLARITY against FORMS, the leaderboard's shading), `test_the_default_report…` (the sources before Gates). On `ce3f698`: 3 failed.
- **Checked:** the common check, 349 passed.

### 5.4 · 2026-11-15
- **Done:** Wording §3 in `ranking.BOARD_HEADERS`, `MARGINAL_HEADERS`, `SAME_AS_BEST`, `separated`; bars builds its headers from them (`_header`), `bars.LOSS` (`↓0`) on every loss and cost column; `rankcmd` the same words, `rankcmd.SHORT` (`worst page`, `± SE`, `× vs best`, `set aside`, `no peer`, `same as best`) and the ASCII glyphs. The record's sources gain `(figure)` (missed in 5.3). Live docs: `documents.md` (the words), `grand-ranking.md` (the marginal's columns, under its 12 KB cap). Three notes, one issue (the marginal's terminal width).
- **Today's strings:** `grep -rn "point loss\|vs strata\|\"± SE\"\|≈ best\|\"unmatched\"\|Confounded:"` in `framework/`: `ranking.py:11` (the module note's glossary, §4's, 5.5), `ranking.py:1044` (the record's note, §4, 5.5), `rankcmd.py:169, 266, 284` and `bars.py:833` (JSON keys and the baseline's own unmatched points, not the marginal's column).
- **Tests:** `test_the_terminal_says_the_summarys_column_words_shortened_only_to_fit_80_characters` and `test_a_marginal_with_no_peer_group_says_what_it_cannot_be_separated_from` (new); seven summary and terminal tests read the new words. On `53a0275`: 9 failed.
- **Checked:** the common check with `test_docs.py`: 959 passed, the two baseline failures.

### 5.5 · 2026-11-15
- **Done:** Wording §4 in the record's choices (`ranking.py`: `COST_NOTES["thresholds"]`, `_stages`, `_pages_stage`, `_gates`, `_order`'s rule and ties, `_marginals_stage`), each with its `lead`; `Method.line` and `as_dict` carry it; bars sets the lead bold (`typeset.text`, `webpage._said`); `rankcmd --method` renders through `Method.line`; the report keeps a lead line a sentence (`line[3] is True` is a stage title). `EFFECT_FORMULA` corrected (over peer groups). The module note's `point loss` is `loss`. `documents.md`: the record's prose. Four notes.
- **Today's strings:** `grep -rn "no gate is applied: a bad page\|the root mean square of its metrics\|the mean of a point's page losses\|it explains the loss and is not in it\|≈ best within\|a vetoed point is in no slice\|no loss can buy"` in `framework/`: only `ranking.py:46`, a field's comment.
- **Tests:** eleven tests read the new lines (`test_stats_ranking.py`, `test_rank_cli.py`, `test_statstable.py`, `test_summary_layout.py`, `test_report_build.py`); `test_the_sections_come…` checks a lead starts its line. On `c7759fc`: 15 failed.
- **Checked:** the common check, 351 passed; `test_docs.py`, the two baseline failures. By eye, the test summary's page 2: each lead bold, its formula under it.

### 5.6 · 2026-11-15
- **Done:** Wording §5: a marginal table's subtitle is `bars.PEERS`; a quantity with no peer group keeps 5.4's `cannot be separated from …` in its place (the peers' line would be false there). `documents.md` says both.
- **Today's strings:** none; the subtitle was empty.
- **Tests:** `test_marginals_and_a_baseline_are_sections…` asserts the line. On `bf2d016`: 1 failed.
- **Checked:** the common check, 351 passed.

### 5.7 · 2026-11-15
- **Done:** Wording §6: a category section's metric line is `<name>: <glyph> <POLARITY>.` then `metrics.describe`, whose threshold sentence is `Costs 0 at …, 1 at …, and grows more slowly beyond (see Cost of a metric).` by polarity, then `Why these: …`; `pull_autocorr`'s note gains its negative values' sentence. `documents.md`: the wording's rule (each term at first use, Wording's order), the metric line; the one title was 5.2's. Two notes.
- **Today's strings:** `grep -rn "Scored from\|compressed beyond: log" framework/ docs/live docs/reference`: none.
- **Tests:** `test_a_metric_describes_itself…` (every metric: the cost sentence, `Why these` when the registry's), `test_a_category_section…` in `test_summary_layout.py` (the metric line, Target Zero, higher), `test_the_default_report…`. On `3179fbb`: 29 failed (the registry test is parametrized over every metric).
- **Checked:** the common check, 351 passed; `test_docs.py`, the two baseline failures; `heimdall make --framework docs` and the schemas regenerated, nothing else changed.

### Phase 5 · verified
Every "Today" string of Wording §1–6 is gone from `framework/` (each step's grep); each "Proposed" is in its owner (`bars`, `ranking`, `metrics`, `rankcmd`), with the deviations in Implementation_Notes; every formula is display maths in the PDF and plain in the HTML (5.1's tests); the record's test holds (`test_the_sections_come…`: every line of the record in the summary).
