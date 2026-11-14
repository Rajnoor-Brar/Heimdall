# Implementation round 05a: the summary set by LaTeX, density, and the A4 layout deleted

Status: planned 2026-11-14 against the code at `e6c695a`. Not started: it runs on the developer's order, after round 04's profile (its step 1.4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 05](../../design_plans/05_documents/00_Plan.md), its phases P1–P4 ("round 05a" in its [Implementation](../../design_plans/05_documents/Implementation.md)). P5–P7 are [round 05b](../05b_document_wording/00_Plan.md). [Functional](../../design_plans/05_documents/Functional.md) §1–3 say what the user meets; not restated here. Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q5.1 | the summary's PDF | typeset by LaTeX, with the report's renderer; the matplotlib layout goes (2026-11-13) |
| Q5.5 | density | `[stats.summary] density` for the summary, `[report] density` for the report (2026-11-13) |
| G5 | without `pdflatex` | the summary is HTML only, and one line says why (2026-11-14) |
| A1 | approval of design plan 05 (this round's part) | yes (2026-11-14) |

**Assumptions that stand:**
1. No number changes. The summary's model (`bars.summary_model`) is unchanged; only its PDF renderer changes.
2. No new dependency (V1): pdflatex, `pdftoppm` and `pdftocairo` are the system's (`/usr/bin`, checked 2026-11-14). Without `pdftoppm` or `pdftocairo` the PNG or SVG pages are not made, and one line says so, as G5 does for the PDF (R5).
3. Density's numbers are the design's first guess, tuned by eye in 3.1 on a copy of a real study's report in `forge/scratch/`; the chosen numbers go in the commit message and the live doc.
4. No work dir is written.

## Found while planning (verified at `e6c695a`)

- **The summary is written by `bars.summary_of`** (`plot/figures/bars.py:886-900`), not `bars.write`: it writes `summary.html` through `webpage.render(document, paper.note_numbers(document), paper)` and then `paper.write(...)` (`:900`). The design's `bars.write` is this function.
- **`paper.py` is 750 lines** and is loaded by `plugins.load` (`bars.py:33`); `report.py` reaches it as `bars.paper` (`:1509, :1522`) and imports matplotlib for its text measure (`:1472`). `typeset` and `webpage` take it as their `scale` argument (`typeset.py:9`, `webpage.py:10-11`).
- **`DPIS = (100, 150)`** (`paper.py:66`); 150 is the PNG resolution the design keeps.
- **`layout.pdflatex(source, what, runs)`** (`plot/figures/layout.py:108`) raises `ValueError` when pdflatex is not on `PATH` (`:111-112`) and on a TeX error. Reused.
- **The report's preamble** is `report.PREAMBLE` (`report.py:1821`) with `hyperref` loaded `hidelinks` (`:1839`). The summary wants coloured links (Functional §1: "the contents and every 'see …' are links"). → R3: one shared preamble, and each document sets its own `\hypersetup`.
- **`[stats.summary]` would be the schema's first three-level key.** `run.toml`'s keys are two levels (`[stats.sets]`, `[stats.metrics]`…, `:1039-1089`); a key of `type = "table"` exists (`[ranking.thresholds]`, `:1116-1118`). → R6.
- **`[report] size` and `[report] columns` exist** (`schema/report.toml:51, 67`), as the design says.
- **The `.tex` has no folder in the design** ("the set's working folder in `.cache/`"). `_tables` knows each set's page configs, under `.cache/` (`plot.py:1897`). → R4.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts; round 04's step 1.4 is done | round 04 step 1.4 | XS |
| 1 | [`document.py`](P1_document.md) | a pure move: every test passes unchanged | 0 | S, 1.1 |
| 2 | [The summary by LaTeX](P2_summary.md) | the fixture Run's `summary.pdf` by pdflatex, linked contents, every section in `pdftotext`; PNG and SVG from it; HTML only without TeX; a TeX error fails the set | 1 | M, 2.1–2.3 |
| 3 | [Density](P3_density.md) | each level builds both documents; an explicit `size` wins | 2 | S, 3.1 |
| 4 | [The layout deleted](P4_delete.md) | `paper.py` gone; nothing names it; live doc; full suite | 2 | XS, 4.1–4.2 |

Frontier: in order.

**Milestones.** None mid-round. The round ends at 4.2.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log. A pure move (1.1) instead shows the suite unchanged.
- **The live doc** is `docs/live/documents.md` (`affects: plots-statistics, reports, settings-report`), begun at 2.2.
- **Mark the source** with ` · closed <step>` in the design file.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The new module | `framework/plot/figures/document.py`: the model (`Cell`, `Row`, `Table`, `Ranking`, `Text`, `Section`, `Document`), the numbers' helpers (`shown`, `reach`, `absurd_from`, `any_cut`, `colour_of`, `note_numbers`, `footnote` and their constants), the text measure (`width`, `wrap`, `_words`, `_renderers`, `is_math`, `DPIS`), loaded by `plugins.load` as `paper.py` is | Design P1 |
| R2 | `scale` | `typeset` and `webpage` take `document` as their `scale`; `report.py` reaches it as `bars.document` | the same seam, a new module |
| R3 | The preamble | `typeset.PREAMBLE` holds the font, colour and table macros now in `report.PREAMBLE`; `report._preamble` adds the report's `\hypersetup{hidelinks}`, `typeset.summary` adds `\hypersetup{colorlinks, linkcolor=<the accent>}` and `\tableofcontents`. The report's `.tex` is the same text before and after 2.1, but for the move | one preamble; each its links |
| R4 | Where `summary.tex` is built | `<the set's first page config's folder>/summary/` under `.cache/`; `_tables` passes it to `write_set`, which passes it to `bars.summary_of(…, work=…)`. The PDF is copied to `statistics/<set>/summary.pdf`; on a TeX error the `.tex` and `.log` stay in `work` and the line names them | results/ holds outputs only |
| R5 | PNG and SVG | `pdftoppm -r 150 -png <pdf> <dir>/summary` then renamed to `summary_NN.png` (two digits, from 01); `pdftocairo -svg` a page, `summary_NN.svg`. Without the tool: `stats: summary PNG pages not made: pdftoppm is not on PATH` (or `pdftocairo` for SVG), exit unchanged | one source of pages; no new dependency |
| R6 | `[stats.summary]` | a schema key `[stats.summary]` of `type = "table"`, whose one allowed key is `density` (one of the five levels), checked where `[stats]` is checked (`config.py`); written into the Run's plot document with `[stats]`; in no identity | the decided name, in the schema's existing forms |
| R7 | The density table | `framework/schema/latex.toml` gains `[density.<level>]` tables: `body`, `table`, `stretch`, `parskip`, `display`, `columns`; read by `typeset` for both documents. If `latex.toml`'s loader cannot hold them, a constant `typeset.DENSITY` instead, and the log says so | one table for both documents |
| R8 | `size` and `columns` beside `density` | each given key wins for itself | Functional §3 |
| R9 | A TeX error | `_tables` catches the `ValueError` of the summary: `stats: <set>: summary.pdf failed: <first TeX error line> (log: <path>)`, the set counted failed, the drawing's exit 1; `statistics.csv`, its sidecar, the bar graphs and `summary.html` are kept | Functional §1 |
| R10 | The links test | the PDF holds `/Link` annotations (`/Subtype /Link` in the file's bytes, after `qpdf --qdf` if it is on the machine, else by `pdftotext -layout` finding the contents and the PDF holding `/Annots`) | Implementation 2.2 |

## Always / Never

- **Always:** the model unchanged; `summary.html` written whatever happens to the PDF; a number never changed.
- **Never:** a new dependency; MathJax or any script in `summary.html`; the `.tex` written under `results/`.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | not started | |
| 1.1 | not started | |
| 2.1 | not started | |
| 2.2 | not started | |
| 2.3 | not started | |
| 3.1 | not started | |
| 4.1 | not started | |
| 4.2 | not started | |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | `summary.pdf` by pdflatex, links | 2.2 |
| Functional §1 | PNG and SVG from the PDF | 2.2 (R5) |
| Functional §1 | without pdflatex | 2.3 |
| Functional §1 | a failing pdflatex | 2.3 (R9) |
| Functional §2 | display maths | round 05b, step 5.1 (it needs the record's `formula` field) |
| Functional §3 | density, both documents; `size` and `columns` win | 3.1 |
| Design P1 | `document.py` | 1.1 |
| Design P2 | one preamble | 2.1 |
| Design P4 | `paper.py` deleted | 4.1 |
| Implementation § round end | fast and slow suites | 4.2 |
