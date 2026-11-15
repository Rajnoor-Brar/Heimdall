# Implementation round 07: alphas, fills, `fill_between`, seven title slots

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-15, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 07](../../design_plans/07_labels_fills/00_Plan.md), its [Functional](../../design_plans/07_labels_fills/Functional.md) (the keys and the drawing, not restated here) and [Design](../../design_plans/07_labels_fills/Design.md). Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q4.1 | titles | `[plot.titles]`, overridable by a set's and a figure's `titles`, key by key; `title`, `title_left`, `title_right` refused in a config; `heimdall migrate` rewrites them; an older plot document mapped on read (2026-11-13) |
| Q4.2 | the slots | three right slots along the main frame and `right_ratio` beside the ratio pad: seven (2026-11-13) |
| Q4.3 | the band | `curves.errors = "band"` stays, apart from the fill; each has its own alpha (2026-11-13) |
| Q4.4 | the alphas | 0.25 in both backends, in a commit of its own (2026-11-13) |
| Q4.5 | `fill = "zero"` on a log axis | refused, naming `"axis"` (2026-11-13) |
| A1 | approval of design plan 07 | yes (2026-11-14) |

**Assumptions that stand:**
1. Paint is rebuilt in this round, alone: plot-only and safe (invariants). Before each build, `make -n` shows that only `Paint.exe` is remade; if anything else would be (`App_Pythia`, `App_yd2rt`, a module, a plugin), the build is not run, and the step is `blocked`.
2. No statistic changes; no identity changes.
3. A real study's configs are not migrated: the developer runs `heimdall migrate <A>/<E>` when they choose. The round's report names the command.

## Found while planning (verified at `e6c695a`)

- **There are no mpl reference PNGs in the repo.** `find tests -name '*.png'` is empty, and `tests/golden/` holds only `identity_parts.json`. The audit's "mpl's 104 PNGs are the check that exists" (audit 04) is wrong, and the design inherited it (Design P1, design step 1.2). → R1: the round makes its own before and after, in scratch: the fixture's pages drawn by both backends at the round's base commit, their sha256 kept, and each later step compared against them. The only test-held count is `test_plot_stage.py:391` (17 mpl PNGs a cell).
- **The heat map draws its own title** (`src/Apps/Paint/Draw.hh:795-799`, `page.title` alone, align 21). → 4.3 draws the top slots there too; a right slot on a heat map is refused (Design P4).
- **mpl's titles** are drawn by `_titles(ax, page)` (`framework/plot/mpl/backend.py:362`), and `titled` (`:134`) reads the three old keys to choose a tight bounding box. Both move to `titles`.
- **Paint's style defaults** are `src/Apps/Paint/base.toml` (`errors = "bars"` at `:33`): the "style schema" the design names. `band_alpha`, `fill_alpha`, `fill` and `text.side` go there.
- **The alpha sites** are as the design says: Paint `Draw.hh:278` (0.3) and `:295` (0.25); mpl `backend.py:494` and `:524` (0.2).
- **Paint is built** by the Makefile's alias `src/Apps/Paint.exe` (`Makefile:13, 26-31`), through `heimdall make --framework src/Apps/Paint.exe`.
- **`check_curve_style`** is `framework/runner/sweep.py:176`.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone. A Paint build: `make -n` first, then `taskset -c 0-5 nice -n 10 heimdall make --framework src/Apps/Paint.exe`; never `make all`.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts; the fixture's pages in both backends hashed (R1) | none | S |
| 1 | [Alphas](P1_alphas.md) | EPS probed; both backends read `band_alpha`, 0.25; the only pages that change are those with a band | 0 | S, 1.1–1.2 |
| 2 | [`fill`](P2_fill.md) | a page of each fill in both backends, agreeing; `"zero"` on log refused | 1 | M, 2.1–2.2 |
| 3 | [`fill_between`](P3_fill_between.md) | an envelope from two named curves, both backends, both pads | 2 | M, 3.1–3.2 |
| 4 | [Seven title slots](P4_titles.md) | all seven shown in both backends; old keys refused, migrated, mapped on read; a `top_center`-only page equal to a `title` page; live doc; full suite | 0 | M, 4.1–4.4 |

Frontier: in order. Phase 4 needs only phase 0, but runs last: phases 1–4 all rebuild Paint and edit `Draw.hh`.

**Milestones.** ⏸ after 1.2, the one commit that changes existing pages: report which pages changed (from R1's hashes), then go on.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **Pages before and after:** each drawing step compares the fixture's pages with R1's hashes and says which changed and why.
- **The live doc** is `docs/live/titles-fills.md` (`affects: plots-style, settings-style, settings-plot, plot-backends`), begun at 1.2.
- **Mark the source** with ` · closed <step>` in the design file.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- A build that would remake more than Paint: do not build; Implementation_Issues; the step `blocked`.
- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The pages' baseline | at 0.1: the fixture Run drawn into `forge/scratch/07/before/` with `[plot] backend = ["root", "mpl"]`, every PNG's sha256 in `before.sha256`; the same drawing after each drawing step into `after-<step>/`, compared | no golden PNGs exist |
| R2 | The style keys | in `src/Apps/Paint/base.toml`: `curves.band_alpha = 0.25`, `curves.fill = "none"`, `curves.fill_alpha = 0.25`, `text.side = 9.0`; read by Paint's `Style` (`Style.hh`/`Page.hh`) and by mpl, both listed in `framework/plot/mpl/backend.toml` | one default for both |
| R3 | A look's new keys | `fill`, `fill_alpha`, `fill_colour` beside `colour`, `line`, `width` in `check_curve_style`, with the same checks (a colour, [0, 1], one of three words) | Design P2 |
| R4 | `fill = "zero"` with `logy` | refused in the plot stage's page check: `<page>: fill = "zero" needs a linear y axis: "axis" fills to the frame's bottom` | Q4.5 |
| R5 | `fill_between` | a page key, a list of `{from, to, colour, alpha, label}` resolved where `reference` is resolved (`plot.py`); one curve a filter, or refused naming the count; binnings compared as a merge compares them (the implementer reuses that check), refused naming the first edge that differs | Design P3 |
| R6 | Drawing order | fills in curve order, then `fill_between`, then bands, then lines | Functional §2 |
| R7 | The ratio pad | `fill_between` drawn there, divided by the reference; `fill = "zero"` and `"axis"` not | the design's log |
| R8 | The old title keys | refused in `[plot]`, `[plot.sets.*]`, `[plot.figures.*]` when a config is read (`config.py`), with "title is now titles.top_center" and the hint `heimdall migrate <A>/<E> rewrites it`; never under `[cfgs.*]` or `[configuration]`; mapped on read in `plotdoc.load` for an older plot document, and in a record's snapshot (as R9 of the Grand Ranking round did for `[score]`) | Q4.1; an older Run still draws |
| R9 | `migrate` | a rule in `migrate.py` rewriting the three page keys to a `titles` table at their level; a configuration's `title` untouched; the fixture work dir's configs migrated in the same commit | Design P4 |
| R10 | The right slots | Paint `TLatex` at 270°, hung from the frame's top, middle and bottom and the ratio pad's middle, past the right axis labels and an `out-right` legend; the right margin grows by `side × look.px` plus a gap; mpl `fig.text(…, rotation=270)` with the margin grown the same way | Design P4 |
| R11 | EPS | 1.1's finding becomes `band_alpha`'s and `fill_alpha`'s note in `base.toml` and the reference | the design's open question |

## Always / Never

- **Always:** a page that sets none of the new keys is the same, after 1.2, as R1's; root and mpl agree on what is shaded; a fill changes no statistic.
- **Never:** a change to a configuration's own `title`; a new identity part; `make all`; a build that remakes anything but Paint.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | 489b01d |
| 1.1 | done | 489b01d |
| 1.2 | done | e0d9bdf |
| 2.1 | done | 6d0e47b |
| 2.2 | done | 06b8f91 |
| 3.1 | done | e83492d |
| 3.2 | done | 67120fd |
| 4.1 | done | e36c976 |
| 4.2 | done | cb64bb6 |
| 4.3 | done | f148aca |
| 4.4 | done | (this commit) |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | the seven slots, the right ones turned, the margin | 4.3 |
| Functional §1 | refused on a heat map | 4.1 |
| Functional §1 | the old keys refused, migrated, mapped on read | 4.1, 4.2 |
| Functional §1 | `text.side` | 4.3 |
| Functional §2 | `band_alpha`, `fill_alpha` | 1.2 |
| Functional §2 | `fill`, `fill_colour`, gaps, the legend box | 2.1, 2.2 |
| Functional §2 | `fill_between`, both pads, its refusals | 3.1, 3.2 |
| Functional §2 | no statistic changes | 2.2's check (the statistics' sha256 unchanged) |
| Design § Not yet specified | EPS | 1.1 |
| Implementation § The work dir | a real study's migrate | the report's line (Assumption 3) |
| Implementation § round end | fast and slow suites | 4.4 |
