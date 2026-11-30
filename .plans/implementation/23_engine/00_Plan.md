# Round 23: the numpy engine, and mpl and the statistics on it

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** It ends at a ⏸: the developer compares the copy, old against new, and round 24 waits for that word.

## The gate

From design plan 16's gates (2026-11-30):

- **Q1.** The engine matches Paint before Paint goes: ranges and legend places to 1e-9 relative, ratios and statistics to 1e-12, mpl pages byte for byte.
- **Q2.** The answers come from the fixtures (committed) and one real Run's copy (scratch).
- **Q3.** No new ROOT merge (P2.6); old `.root` files are left on disk.
- **Q7.** `best` is matplotlib's `loc="best"`: P1.6 ports `auto` only, and `best` pages leave the byte parity, listed in `changed.txt`.
- **Q20.** Data's low and high errors are averaged as Paint does; the engine keeps both.
- **Q24.** The fixtures' goldens go into `tests/golden/paint/`, never regenerated.

**Assumptions written for this round:**
1. The engine is `framework/plot/engine/`, a package of the `plot` tree, imported as `plot.engine` the way `framework/plot/mpl/` is reached today (`plugins` or `sys.path`, whichever `mpl/backend.py` uses: read it at P1.1). It gets a line in `test_imports`' ranks, below `runner.plot*`.
2. `Page` gains `numbers: PageNumbers | None` (P2.3). `ranges` stays a dict filled from `numbers.to_ranges()` until round 24, so nothing reading it breaks mid-round.
3. Paint keeps running in this round (`backend = ["root", "mpl"]` on the copy, `"root"` the default) until P2.6 makes `"mpl"` the default. Paint's tests keep passing to the round's end.
4. A page whose golden differs is never "fixed" by editing the golden (mpl_common § The stop rule).
5. `forge/scratch/mpl-only/` holds `goldens.py`, `compare.py`, `env.sh`, `answers/`, `hashes.txt`, `times.txt`, `changed.txt`.

## Found while planning (at `909c126`)

- **Paint's per-page order** is `main.cc` `one()` (`:127-298`): load (`Draw.hh:51-80`, TH1 or TGraphAsymmErrors, the latter's y error the mean of low and high, `:71`), void (`voidMask`, `applyVoid`), align (`alignTo`), normalise, envelope, x range (`autoRange` or `fullRange`, `xWithGutter`), the statistics' span, explicit x ends, logit x, `yRange`, explicit y ends, logit y, the legend place, then `stats.json` and `ranges.json`.
- **`bestLegend`** (`Draw.hh:680`) sizes the box by counting characters; not ported (Q7).
- **What reads Paint's files:** `plot.py:519-563` (`ranges.json` into `page.ranges`), `stats/table.py:55-80` and `statstable.py:52-60` (`stats.json`), `stats/bins.py:65-79`.
- **Where ROOT names enter the page document:** `plot_pages.py:542-546`, `:647`, `:725`, `plot.py:135`; the merges at `plot_pages.py:81`, `:91`, `:98`, `:177`; data's conversion at `:604-607`.
- **The existing oracle:** `test_paint.py` already compares Paint to v1's legacy ranges and voids (`legacy_ranges`, `legacy_voids`, `:64-80`); P1's tests take those cases too.
- **mpl's determinism:** today's `savefig` writes a creation date in PDFs; P0.5 fixes it before any hash is taken.
- **I-168's copy** exists at `~/Himinbjorg/forge/scratch/stats-profile/work/` (783 MB); its env script did not survive (P0.4).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P0](P0_goldens.md) | Paint's answers recorded | goldens committed; the copy's answers and hashes in scratch | none | M |
| [P1](P1_engine.md) | the numpy engine | `PYT tests/runner/test_engine*.py` green; `compare.py` 0 differences on the copy | P0 | L (8 steps, each ≤ M) |
| [P2](P2_switch.md) | mpl and the statistics read the engine; no ROOT merges | fixtures' mpl pages byte-identical (but `best`); the copy's statistics identical | P1 | L (7 steps, each ≤ M) |

The fast suite runs at the ends of P1 and P2, and both suites at the round's end. **⏸ after P2.7.**

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| port, then redefine | the engine reproduces Paint; changes come in round 25 | a number that moves is a choice, never a porting slip |
| `best` | matplotlib's, from P2.2 | Q7 |
| the goldens | committed, frozen | Q24 |
| ROOT merges | stop at P2.6, old files left | Q3 |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: the statistics of every set equal to the old to 1e-12; Paint's own tests still pass at the round's end.

## The ledger

| Source item | Home |
|---|---|
| design 16 P0.1–P0.5 | P0.1–P0.5 |
| design 16 P1.1–P1.8 | P1.1–P1.8 |
| design 16 P2.1–P2.7 | P2.1–P2.7 |
| Q1, Q2, Q3, Q7, Q20, Q24 | the gate |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-01: built to the ⏸ after P2.7. P0 (`16d44d7` and the goldens), P1 (`aeae42f`, `f75c3a2`, `0e9490c`, `fc6f84e`, `8dee026`, `7e77184`), P2 (`c4bc68f`, `dbcea08`, `82b5b84`, `e462fd5`, `a6a2ba6`, `412d7cc`, `1c575e5`); P2.7 on the copy in scratch: 984 of 984 mpl pages and all statistics equal P0.4's. Round's end: fast suite 3764 passed, 3 skipped, 1 failed, `test_docs` on the stable `plot-backends.md`, which names the deleted `mpl/transforms.py` (the developer's to order, Notes.md); slow suite 181 passed, 5 failed: P2.6's default, fixed in `1c575e5`, and those 5 then passed alone. Lint and types clean. **⏸ The developer compares the copy; round 24 waits for the word.** Deviations in [Implementation_Notes.md](Implementation_Notes.md).
