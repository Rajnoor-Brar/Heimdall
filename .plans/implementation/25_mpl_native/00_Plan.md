# Round 25: matplotlib's own terms, and its speed

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** It ends at a ⏸: the developer reads `changed.txt`'s pages.

## The gate

- **Q4.** ROOT-worded keys renamed in matplotlib's terms, every default keeping today's pages (P4.4's table); old names are ordinary unknown keys, listed in `test_plot_tree.OLD_TO_NEW`.
- **Q8.** pdf, png, svg and eps kept.
- **Q9, Q17.** Pagella embedded as TrueType (`pdf.fonttype = 42`); every PDF's bytes change once, PNGs do not.
- **Q19.** Moot (Q7): P4.6 is empty.

**Assumptions written for this round:**
1. A worker's reused figure is reset by removing its axes' children and resetting limits, scales, locators, formatters and texts; if a page cannot be made byte-identical that way, it gets a fresh figure, and Implementation_Notes says which layout (the stop rule's fallback, P4.3).
2. `changed.txt` lists every file whose bytes changed, with the step that changed it.

## Found while planning (at `909c126`)

- **pyplot today:** `mpl/backend.py:172-183` (`plt.rcParams.update`, `plt.figure`, `plt.close`), `bars.py:180`, `:214-238`.
- **Found at round 23's close (2026-12-01):** mpl's ratio pad still draws asymmetric errors (`on_bins`), while the engine's `ratio_of` is Paint's symmetric one; the statistics are unaffected. Making the pad draw the engine's ratio is a change of the drawing, so it is listed in `changed.txt` if done here (round 23's note, P2.2).
- **The ROOT-worded keys:** `base.toml`'s `ratio.divisions` (`backend.py:392-393`), `axes.title_offset` (`:515-530`), the no-gutter y range (`:579-596`), a heat map's ranges (`:474-486`), `output.font`'s words.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P4](P4_mpl_native.md) | no pyplot; one figure a layout; keys renamed; TrueType PDFs; the copy timed | untouched pages byte-identical; `changed.txt` read; times logged | round 24 | L (6 working steps, each ≤ M) |

The fast suite runs after P4.3 and P4.5, and both suites at the round's end. **⏸ after P4.7.**

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| new keys' defaults | today's looks | Q4: no page changes unless asked |
| reuse fallback | a fresh figure for a layout that cannot be reset byte-identically | the bytes are the check |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: a page no step means to change stays byte-identical.

## The ledger

| Source item | Home |
|---|---|
| design 16 P4.1 | round 22 P2.1 |
| design 16 P4.2–P4.7 | P4.2–P4.7 (P4.6 empty, Q7) |
| Q4, Q8, Q9, Q17, Q19 | the gate |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built through P4.7 on the developer's order, with P4.4b–P4.4f added on their word (ticks table, grid under the frame, native titles top-left, one layer hierarchy, log ratio pad with base-only `log_limits`, `legend.data_marker`); last commit `d8c4ada`. Steps and checks in [P4_mpl_native.md](P4_mpl_native.md); open items in [Implementation_Issues.md](Implementation_Issues.md).
- Suites at the end: slow 128 passed, 3 failed (`test_each_key_changes_what_mpl_draws[output.size, output.margins.top, output.margins.bottom]`), all three from the developer's uncommitted base.toml edits (they pass with the committed base.toml, checked in a worktree). Fast: the palette failures and the `test_complete` lock failures, both logged, the latter also at `3b0de6b`.
- **⏸ reached.** The developer reads `~/Himinbjorg/forge/scratch/mpl-only/changed.txt`'s pages. Round 26 waits for that.
