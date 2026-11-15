# 05 · Design spec

## Today, in the code

- `bars.summary_model` builds the summary as a `paper.Document` (V196). `bars.write`'s end calls `paper.write(document, target, formats, title, plt)` (`bars.py:900`), which lays it out on A4 with matplotlib (`paper.py:706-732`, and the shape and fit functions `:292-605`) and saves PDF pages through `PdfPages`.
- `webpage.render` writes the same document as HTML. It reads `paper.py` for `shown`, `reach` and the colours (`webpage.py:10-11, 29, 198`).
- The report typesets the same document with `typeset.document(shown, paper.note_numbers(shown), bars.paper, tex, TEXT_W)` (`report.py:1522`). `typeset` reads `paper` as its `scale` argument: its text-width measure (`paper.width`, `wrap`) sizes the LaTeX columns (`typeset.py:52-60`).
- `layout.pdflatex(source, what, runs)` (`layout.py:108`) runs pdflatex, and raises when it is not on `PATH` (`:111-112`).
- The report's preamble is `report.PREAMBLE` (`report.py:1821`), with `_preamble(plan)` (`:1953`). It loads `hyperref` (`:1839`).

## P1 · `document.py` · closed 1.1

A pure move. `framework/plot/figures/document.py` takes from `paper.py`:
- the model's dataclasses: `Cell`, `Row`, `Table`, `Ranking`, `Text`, `Section`, `Document` (`paper.py:70-131`);
- the numbers' helpers: `shown`, `reach`, `absurd_from`, `any_cut`, `colour_of`, `note_numbers`, `footnote`, and the colour and cut constants they use (`:36-66`, `:325-362`, `:439-463`);
- the text measure: `width`, `wrap`, `_words`, `_renderers`, `is_math` (`:158-210`). They still use matplotlib's text engine, which stays lazily imported.

`paper.py` imports them back, so every caller works unchanged in P1. `bars`, `webpage` and `typeset` then import `document` directly. `plugins.load` of `paper.py` in `bars.py:33` becomes a load of `document.py`.

## P2 · The summary through LaTeX · closed 2.3

A function `typeset.summary(document, numbers, tex, width, look) -> str`: a whole `.tex` file, made of:
- a preamble shared with the report: `report.PREAMBLE`'s font, colour and table macros move to `typeset.PREAMBLE` (or `framework/schema/latex.toml`, if that already holds the macros; the implementer reads it) and both documents use it;
- `hyperref` with `colorlinks`, and `\tableofcontents` built from the sections;
- the body: `typeset.document(document, numbers, document_module, tex, width)`, unchanged.

`bars.write` then:
1. writes `summary.tex` into the set's working folder in `.cache/` (not under `results/`);
2. calls `layout.pdflatex(source, "the summary", runs=2)` and copies the PDF to `statistics/<set>/summary.pdf`;
3. for each other format, runs `pdftoppm -r <dpi> -png` or `pdftocairo -svg` on the PDF, into `statistics/<set>/summary/summary_NN.<fmt>`. The dpi is `paper.DPIS[1]` (150), kept in `document.py`;
4. when `shutil.which("pdflatex")` is None: writes the HTML only, and says the line of [Functional](Functional.md) §1;
5. on a TeX error: raises the `ValueError` that `layout.pdflatex` raises, which `_tables` turns into a failed set with its line.

**A display formula.** The method record's choices (`stats/ranking.py`) gain an optional `formula` (LaTeX) beside `note` (prose). `typeset` sets it as `\[ … \]` after the prose; `webpage` shows a plain form, from `typeset.PROSE_MATH`'s mapping run backwards, or from a `formula_text` field when the mapping cannot. A test asserts that every `formula` has a plain form. · closed 05b 5.1

**The record's test (V281)** is unchanged in rule. Its expected strings change in P5, not in P2.

## P3 · Density · closed 3.1

One table, in `framework/schema/report.toml` (or a constant in `typeset.py` if a schema table cannot hold it): level → body size, table size, line stretch, `\parskip`, the space around a display, figure columns. Both documents read it.
- `[report] density`: a key in `report.toml`'s schema, choices the five levels, default `normal`. `size` and `columns` stay; when either is given, it wins for itself.
- `[stats.summary] density`: a key in `run.toml`'s schema under `[stats]`, written into the Run's plot document with `[stats]`, plot-only (in no identity).

## P4 · Deleting the layout · closed 4.1

`paper.py` keeps nothing but the A4 layout (`pages`, `piece_height`, `_fit`, `_table_shape`, `_ranking_shape`, `figure`, `write` and their constants). Once P2 is in, nothing calls it: `grep -rn "paper\." framework/` shows no caller. It is deleted, with `tests/runner/test_summary_layout.py`'s layout-only tests; the tests that check the model move to the model.

## P5 · Wording

Applied from [Wording](Wording.md), in the strings' owners:
- the registry's `note` and `why` (`stats/metrics.py`), and the category questions;
- the method record's choice notes (`stats/ranking.py`);
- the front matter and the reading key (`bars._front`, `_worked`, `bars.py`);
- the headers (`bars.py:727`, `rankcmd.py:240`, the leaderboard's);
- the report's method sections (`report.py`, `METHOD_TITLE` at `:1464`).

## P6 · The bugs

The procedure of [Implementation](Implementation.md) P6. Classes to look for, from the audit: overfull tables and text into the margin; a figure split from its caption; wrong column counts for odd panel numbers; a glyph missing from TeX Gyre Heros (→, ≈, ×, ±, →0); underscores and `$` in names escaping wrongly; long point names in headers; an empty section left with its title; colour boxes behind text in `xcolor` tables.

## P7 · The fallback

In the report's own drawing step (where it draws what a source has not drawn), per missing page:
- `config.with_name(config.name + ".ranges.json")` exists → draw that page with the mpl backend into the report's cache, and mark it in the plan as `fallback = "mpl"`;
- otherwise → `missing = "Paint did not read it"`.

The front page and `--list` print both lists. Heat maps keep today's message.
