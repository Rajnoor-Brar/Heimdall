# 06 · Sets and paging: derived axes, `where`, a list of `pages`; short figures inline

Stage 2, design plan. Source: audit [03](../../Audit/03_Sets_Paging.md), answered 2026-11-13 (Q3.1–Q3.5), refined by G3 and G11 of the [index](../00_Index.md). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## Vetting

- **3a: useful, high.** A real study's plot file writes six sets (`beam1_18`, `beam1_10`, `beam1_9`, `beam1_5`, `beam2_275`, `beam2_130`) that differ only in which energies they take. One set of about ten lines replaces them, and a new energy needs no new set.
- **The obstacle is real** (audit 3a): `beam1` is not a quantity but a part of `energies`' values. **Today's check adds (C4):** the values are lists, `[E_e, E_p]` (e.g. `[18, 275]`). So the part is an index into the value. That needs no regex in TOML, and gives numbers, which sort and format as numbers (`b1_09`).
- **Cost: M, less than the audit's option A implied.** The set code resolves every filter through the quantities and each member's value indices (`sweep.set_cells`, `sweep.py:663-700`, `values_of` at `:551`). If the plot document's loader adds derived axes as quantities of the document, with each member's derived indices beside its own, then `pages`, `curves`, `look` and `reference` take them with no change to the set code. Only `where`, a list of `pages`, and the curve label are new code.
- **3b: useful, low-medium; cost XS.** The writer already writes some tables inline (`plotdoc.HEADERS`, `plotdoc.py:167-170`). A short figure becomes one more.
- **What the user meets:** a new table of a few lines, used by name in sets as a quantity is. The explicit sets keep working, and are never refused.
- **A naming collision (G11):** the plot document already has `[axes]`, meaning the swept quantities (`vary`, `plot_points`, `combine`, `fixed`; `plotdoc.py:442, 514`). `[plot.axes]` beside it would give "axes" two meanings in one file, the class of I-153 ("tag names three things"). This plan writes `[plot.derived]`, pending G11.
- **Verdict: build.**

## Decisions taken

| Id | Decision |
|---|---|
| Q3.1 | **Derived axes, with `where` and a list of `pages`** |
| Q3.2 → G3 | **A derived axis takes a part of a list value (`part = 0`)**; a regex over the tag waits for a quantity that needs it |
| Q3.3 | **A derived axis is refused in `[ranking].by`** for now |
| Q3.4 | **For 3b, only the writer changes:** a short figure stays on one line |
| Q3.5 | **No other paging idea** in this round |
| G11 | the table is `[plot.derived]`, not `[plot.axes]` (pending the gate) |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| Where a derived axis is made | in `plotdoc.load`: added to the document's quantities, and each member's derived index added beside its own | the set code then needs no change for `pages`, `curves`, `look` and `reference` |
| The order of a derived axis's values | first appearance in its source's order; a set writes its own order as a list (`pages = { beam1 = [18, 10, 9, 5] }`) | the existing rule for "all" and for a list (`sweep.resolve`, `:558-561`), so nothing new |
| A curve's label on a derived page | a source quantity is labelled by its derived axes that vary on the page, not by its own tag | on `b1_18` the curves differ in E_p, and "275" says it; "18x275" repeats the page |
| "Short" for 3b | the figure's inline form fits in 100 columns | the audit's figure; one constant |
| A derived axis named like a quantity | refused | one name, one thing |

## Not yet specified

- None that is a question, once G3 and G11 are answered.

## Always / Never

- **Always:** derived axes are plot-time only, in no identity (they live under `[plot]`); `--style-sync` carries them; `heimdall plot --plan` lists derived cells as any cells.
- **Never:** a refusal of an explicit set that works today; a change to `[members]` in a plot document; a derived axis in `[ranking].by`.

## Phases

| Phase | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | `[plot.derived]`: schema, made in the loader | `--plan` of a fixture with a derived axis lists its values; a bad `part` is refused naming the point | G3, G11 | S |
| P2 | derived axes in `pages`, `curves`, `look`; the curve label | the four explicit beam sets and the one derived set draw the same pages, file for file | P1 | S |
| P3 | `where`; a list of `pages` | "by beam1 and by beam2" is one set; `where` neither pages nor names | P1 | S |
| P4 | short figures inline (3b) | a document read and written back is unchanged; inline figures stay inline | none | XS |

## Progress

| Phase | Status |
|---|---|
| P1–P4 | not started |
