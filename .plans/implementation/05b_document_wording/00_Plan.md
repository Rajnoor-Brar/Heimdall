# Implementation round 05b: the documents' wording, display maths, the report's bugs, the narrowed fallback

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-15, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 05](../../design_plans/05_documents/00_Plan.md), its phases P5–P7 ("round 05b" in its [Implementation](../../design_plans/05_documents/Implementation.md)), and its [Wording](../../design_plans/05_documents/Wording.md), which holds every string this round writes. [Functional](../../design_plans/05_documents/Functional.md) §2, §4–6 say what the reader meets. Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q5.4 | "How points are made" | the method sections: "How the numbers are made", with "How points are ranked" (2026-11-13) |
| Q5.6 | the marginal's ratio | `× vs peers`, and "peer groups" for the count (2026-11-13) |
| Q5.7 | the wording | specified now, in [Wording](../../design_plans/05_documents/Wording.md) (2026-11-13) |
| G6 | the fallback | a page Paint read but failed to draw falls back to mpl; a page with no ranges file is named on the front page, with why, and not drawn (2026-11-14) |
| A1 | approval of design plan 05 (this round's part) | yes (2026-11-14) |
| A2 | the two real Runs read for bugs | yes (2026-11-14): the two largest Runs with statistics among the work dirs `workdirs.toml` lists, copied into scratch, named nowhere in the repo |

**Assumptions that stand:**
1. No number changes; only strings, their typesetting, and what the report does with a figure no backend drew.
2. Round 02's names (Target Zero, the floor, the six glyph forms) are in the code; Wording §2–3 use them.
3. A bug found in 6.1 whose fix reaches beyond the report's and summary's renderers (`report.py`, `typeset.py`, `webpage.py`, `layout.py`, `document.py`, `bars.py`) is not fixed here: it goes to Implementation_Issues.
4. No work dir is written.

## Found while planning (verified at `e6c695a`)

- **Today a figure the build could not draw refuses the whole report.** `report.build` raises "N figure(s) or part(s) were not drawn for the report" when `plan.drawn()` is not empty (`report.py:2431-2433`; `Plan.drawn`, `:758-761`). G6 changes that for figures: a figure with ranges is drawn by mpl, one without is named and left out, and the report is built. A statistics part with no CSV still refuses (G6 is about figures). → R5.
- **The report draws for itself in `_draw_for`** (`report.py:2339`), through `Drawing`s into `.cache/<A>/reports/…/.drawn/` (`:665-675`), with `BACKENDS = ("root", "mpl")` (`:52`). The fallback is a second pass of `_draw_for` for the figures still without a file, with the mpl backend alone.
- **`METHOD_TITLE` is already "How the numbers are made"** (`report.py:1464`); the summary's section says "How these numbers were made". Wording §1 makes them one.
- **The record's choices hold their prose in `Choice` notes** (`stats/ranking.py`, e.g. the marginals stage `:959-970`). `formula` is a new optional field beside it (Design P2).
- **Wording §4 cites `stats/ranking.py:346-347`** for the category and page formulas, and `means.py:76, 471` for the point's. 5.1 checks each formula against its code before writing it (Wording's own instruction), and the log names the line it checked.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | rounds 02 and 05a closed; the fast suite's counts | rounds 02, 05a | XS |
| 5 | [Wording and formulas](P5_wording.md) | every "Today" string of Wording is gone and its "Proposed" is in its owner; each formula is display maths in the PDF and plain in the HTML | 0 | M, 5.1–5.7 |
| 6 | [The report's bugs](P6_bugs.md) | `Bugs.md` lists each defect, and each has its before and after | 0 | S + XS–S a fix |
| 7 | [The fallback](P7_fallback.md) | G6's two cases hold; the live doc; the full suite | 0 | S, 7.1–7.2 |

Frontier: phase 5, then 6, then 7. 7.1 needs nothing of 5 or 6 and may run first.

**Milestones.** ⏸ after 6.1 (the list of defects): report it, then fix them in 6.2…

## How a step is done

- **One concern per commit, staged by path.** One commit a section of Wording (5.2–5.7), one a defect (6.2…). Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **A golden string that changes** is changed in the step that changes it, and named in the log.
- **The live doc** is `docs/live/documents.md` (begun by 05a).
- **Mark the source:** Wording's rows get ` · closed <step>` as their section lands.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Fix inside the step's scope: fix it, note it. Outside it (Assumption 3): an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | A formula in the record | `Choice.formula: str = ""` (LaTeX) and `Choice.formula_text: str = ""` (its plain form); `typeset` sets `\[ … \]` after the prose; `webpage` shows `formula_text` on its own line; a test asserts every `formula` has a `formula_text` | Design P2; no MathJax |
| R2 | Where each string lives | as Design P5 lists: the registry's `note` and `why`, the record's choice notes, `bars._front` and `_worked`, the headers (`bars.MARGINAL_HEADERS`, the leaderboard's, `rankcmd`'s), the report's method sections | Wording's rule: the strings' owners |
| R3 | The terminal headers | `heimdall rank` uses the same header words as the summary (Wording §3), shortened only where a column would pass 80 characters, by a `SHORT` mapping in `rankcmd.py` that a test holds against the long forms | one vocabulary |
| R4 | The defects' crops | `pdftoppm -r 80 -f N -l N -x … -y … -W … -H …` into `forge/scratch/05b/crops/`; `Bugs.md` links them by path and quotes the `.tex` or HTML text where the defect is in text | crops are evidence, not repo content |
| R5 | The fallback | after `_draw_for`, for each figure with no file: its page's `<config>.ranges.json` exists → a `Drawing` with `backends=["mpl"]` for that page alone, and the figure marked `fallback = "mpl"`; none → the figure is removed from its grid, and the plan's `missing` lists `<page>: not drawn (Paint did not read it; heimdall plot … draws it)`. The front page and `--list` show both lists. A statistics part with no CSV still refuses the build | G6; Found while planning |
| R6 | A heat map | Paint's alone, as today: named and left out | G6 |

## Always / Never

- **Always:** the record's test (V281) passes; each fixed defect has a before and after; the HTML has no script.
- **Never:** a number changed; a string written beside the record that restates a rule it holds; a real study named in `Bugs.md`.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | fb03f4f |
| 5.1 | done | fb03f4f |
| 5.2 | done | ce3f698 |
| 5.3 | done | 53a0275 |
| 5.4 | done | c7759fc |
| 5.5 | done | bf2d016 |
| 5.6 | done | 3179fbb |
| 5.7 | done | bc342e6 |
| 6.1 | done | 2b91745 |
| 6.2… | done | 42bd7fd…5517598 |
| 7.1 | done | 328c5c5 |
| 7.2 | done | (this commit) |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §2 | display maths | 5.1 |
| Wording §1 | the front matter | 5.2 |
| Wording §2 | the reading key | 5.3 |
| Wording §3 | headers | 5.4 |
| Wording §4 | the method record | 5.5 |
| Wording §5 | the marginal's line | 5.6 |
| Wording §6 | the metric lines; `pull_autocorr`'s note | 5.7 |
| Functional §5 | the bugs | 6.1, 6.2… |
| Functional §6 | the fallback | 7.1 |
| Implementation § round end | fast and slow suites | 7.2 |
