# Implementation round 06: derived axes, `where`, a list of `pages`; short figures inline

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-15, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 06](../../design_plans/06_sets_paging/00_Plan.md), its [Functional](../../design_plans/06_sets_paging/Functional.md) (the forms a user writes, not restated here) and [Design](../../design_plans/06_sets_paging/Design.md). Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q3.1 | the form | derived axes, with `where` and a list of `pages` (2026-11-13) |
| G3 | how a derived axis is cut | a part of a list value, `part = N` (2026-11-14) |
| Q3.3 | marginals by a derived axis | refused in `[ranking].by` for now (2026-11-13) |
| Q3.4 | short figures | only the writer changes: a short figure stays on one line (2026-11-13) |
| Q3.5 | other paging ideas | none in this round (2026-11-13) |
| G11 | the table's name | `[plot.derived]` (2026-11-14) |
| A1 | approval of design plan 06 | yes (2026-11-14) |

**Assumptions that stand:**
1. Derived axes are plot-time only: built in `plotdoc.load`, in no identity (checked by `tests/runner/test_identity_golden.py`).
2. Every explicit set that works today works unchanged.
3. No work dir is written. The after-the-round probe works on copies.

## Found while planning (verified at `e6c695a`)

- **The source of a derived axis would page by itself.** A swept quantity that neither `pages` nor `curves` names pages on its own (`sweep.py:720-726`: `named`, `loose`, `extra`). `energies` is swept, and a set naming only `beam1` and `beam2` does not name it, so every page would split again by `energies`, one curve a page. The design's "the set code needs no change for `pages` and `curves`" misses this. → R3: a derived axis named in a set names its source too.
- **The value order is the study's, not the design's.** The fixture's `energies` values are `[E_p, E_e]` (`tests/fixtures/work/configs/Demo/inproc_validation.toml:100-106`: `[41, 5]`, `[275, 18]`), where the design's example is `[E_e, E_p]`. `part` is the user's index, so nothing changes in code; the tests use the fixture's order, and the live doc's example says "the part's meaning is the quantity's".
- **A part may be a float.** The fixture holds `[920, 27.5]`. A `tag = "b1_{:02d}"` raises `ValueError` on 27.5. → R4: a format that fails on a part is refused, naming the value's tag and the format.
- **`Quantity` is `config.Quantity`** (`config.py:67`), shared with the planner. A new field with a default changes no identity (identities hash a point's `values` by name, index, tag and value, `record.py:554`, not the dataclass), and the golden test is in 1.1's check.
- **The document's quantities are built by `plotdoc._quantity_of`** (`plotdoc.py:286-296`); the run-level ones (`@run`, `@events`, …) at `:883-902`. Derived axes are added after both.
- **The curve's label is a callable passed to `written`** (`plot.py:958-967`), and cell texts are made from `sweep.label_of(quantity, index)` (`sweep.py:37`, used at `:90-91`, `:757`). 2.1 adds the label rule where the set's curve axes are chosen.
- **The fixture already has a list-valued quantity** (above), so the tests use it; no fixture changes.
- **`--plan`'s listing is `plot.plan_lines`** (`plot.py:1767`).

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts | none | XS |
| 1 | [`[plot.derived]`](P1_derived.md) | a document with a derived axis loads it as a quantity, with each member's index; each refusal names its point; `[ranking].by` refuses it | 0 | S, 1.1–1.2 |
| 2 | [Pages and curves by it](P2_pages_curves.md) | the derived set draws the explicit sets' pages, file for file but for the folder | 1 | S, 2.1 |
| 3 | [`where`, a list of `pages`, `--plan`](P3_where_pages.md) | "by beam1 and by beam2" is one set; `where` neither pages nor names | 1 | S, 3.1–3.3 |
| 4 | [Short figures inline](P4_inline.md) | a read-write-read round trip is unchanged; inline figures stay inline; live doc; full suite | 0 | XS, 4.1–4.2 |

Frontier: in order. Phase 4's 4.1 is independent and may run any time after 0.

**Milestones.** None mid-round. The round ends at 4.2.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/derived-axes.md` (`affects: plots-sets, settings-plot`), begun at 1.1, each step adding to it.
- **Mark the source** with ` · closed <step>` in the design file.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The schema | `[plot.derived]` in `framework/schema/run.toml`, `type = "table"`, each entry `{ from = str, part = int ≥ 0, tag = str (optional), label = str (optional) }`, checked in `plotdoc.load` (and by `heimdall check` through the same function) | Design P1 |
| R2 | The derived quantity | `config.Quantity` gains `derived_from: str \| None = None`; values are the distinct parts in first-appearance order; tags `tag.format(part)` (default `str(part)`), labels `label.format(part)` (default `f"{name} = {part}"`); each member's `values[name]` is the index of its source value's part | Design P1 |
| R3 | The source counts as named | in `set_cells`, the quantities named by a set (`named`, `sweep.py:720`) include the `derived_from` of every derived axis it names in `pages`, `curves` or `where` | Found while planning |
| R4 | Refusals, at load | naming the source and the value's tag: a name already a quantity; a `from` that is not one; a value that is not a list; a `part` past its end; a format that raises on a part; two parts with one tag | Functional §1, and the float case |
| R5 | `[ranking].by` | `"<name> is a derived axis; marginals take quantities (<from>)"`, where `by` is read (`stats/ranking.py:117`) with the document's quantities to hand; if they are not to hand there, at `statstable.ranking_of`, and the log says which | Q3.3 |
| R6 | The curve's label | when a source quantity varies on a page and the set names some of its derived axes, the label shows the derived axes that vary on the page, by their labels, joined by ", ", and not the source's | Functional §3 |
| R7 | `where` | `SET_KEYS` gains `"where"`; `SetSpec.where: dict` shaped by `_filter_shape`; `set_cells` keeps the members matching it before `pages`; its quantities join `named`; a quantity in `where` and in `pages` or `curves` is refused ("a quantity has one role in a set") | Design P3 |
| R8 | A list of `pages` | `_pages_shape` accepts a list of tables; `set_cells` makes each entry's cells in turn, a cell's name made once | Design P3 |
| R9 | "Short" | a figure's inline line, `<name> = { … }`, of at most 100 characters (`plotdoc.INLINE_WIDTH = 100`) is written inline under `[plot.figures]` | Design P4 |
| R10 | The probe after the round | a copy of a real study's plot file and one of its Runs in `forge/scratch/06/`, the six beam sets replaced by one derived set; `heimdall plot --plan` of the copy; the cells reported. The work dir is not written: the developer edits their own file | Implementation § After the round |

## Always / Never

- **Always:** derived axes plot-only and carried by `--style-sync`; `--plan` lists derived cells as any cells.
- **Never:** a refusal of an explicit set that works today; a change to `[members]` or `[axes]` of a plot document; a derived axis in `[ranking].by`.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | b22dd74 |
| 1.1 | done | c258023 |
| 1.2 | done | c1becb5 |
| 2.1 | done | 4b139f2 |
| 3.1 | done | 06cbff2 |
| 3.2 | done | dbb5e4c |
| 3.3 | done | fc98784 |
| 4.1 | done | 76244d3 |
| 4.2 | done | 73a15e3 |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | the table, its values, its formats, its refusals | 1.1 |
| Functional §1 | refused in `[ranking].by` | 1.2 |
| Functional §1 | plot-only; `--style-sync` | 1.1 (a test) |
| Functional §2 | `where` | 3.1 |
| Functional §3 | a list of `pages`; labels by what varies | 3.2, 2.1 (R6) |
| Functional §4 | `--plan`'s listing | 3.3 |
| Functional §4 | the six sets as one, file for file | 2.1 (the fixture), 4.2 (R10, a real study's copy) |
| Functional §5 | short figures inline | 4.1 |
| Design § Overlaps | I-41, I-42, I-133; marginals by a derived axis | not this round: an issue at the close for the last |
