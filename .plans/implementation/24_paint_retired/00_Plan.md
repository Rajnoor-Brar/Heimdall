# Round 24: Paint retired

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md), against `909c126`. The shared rules (how a step is done, the stop rule, the copy, Always / Never) are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** It starts only after the developer's word at round 23's ⏸.

## The gate

- **Q3.** `overlay` keeps `.root` inputs, read with uproot.
- **Q5.** `[plot] backend` retired: an ordinary unknown key. Pages at `plots/[<set>/]…`, with no backend level.
- **Q6.** The developer's work dirs are rewritten by a script, dry run first (P3.7): this answer is the order work.md asks for.
- **Q10.** ROOT stays in the stack (Delphes, yd2rt, plotmerge); only plotting leaves it.
- **Q23.** Round 17 is rewritten without its Paint items (P3.8).

**Assumptions written for this round:**
1. An old Run's `plots/<set>/root/` and `mpl/` folders are read by nothing new and listed by `heimdall clean` as removable; `sweep_sets.RESERVED_SETS` keeps `root` and `mpl`.
2. The work dirs are those `workdirs.toml` lists. The rewrite script reads `heimdall runs` first and refuses a work dir with a live run (work.md § Rewriting).
3. `Paint.exe` stays in `~/Himinbjorg/apps/` (live, read by every checkout); the round's report names it.
4. The style's new home is `framework/plot/style/`; `palettes.toml` stays where it is (`framework/plot/palettes.toml`).

## Found while planning (at `909c126`)

- **Every `"root"` in the runner:** `plot_figures.py:191-194`, `plot.py:16`, `:130`, `:141`, `:469-470`, `:528-573`, `report_sources.py:38`, `plot_checks.py:27`, `plot_pages.py:528`, `sweep_sets.py:18`, `plot_style.py:67`, `mpl/backend.py:67` (`grep -rn '"root"' framework`).
- **A retired form is an ordinary error:** `tests/runner/test_config.py:300` (`backend yoda` is already a case).
- **Renamed paths' test:** `test_plot_tree.OLD_TO_NEW` (`:125`).
- **Paint's tests:** `tests/integration/test_paint.py` (64 tests; arithmetic moved in round 23, drawing tests to move here), `test_paint_bins.py`, `test_one_meaning.py`, `tests/cxx/test_paint_*.cc`.
- **`apps/` is live** (invariants § Never), so Paint.exe is not deleted (assumption 3).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P3](P3_retire.md) | the style moved; `backend` retired; pages without a backend level; Paint's path, files and tests deleted; `overlay` on uproot; work dirs; docs | both suites; `heimdall check` refuses `backend`; grep clean | round 23's ⏸ | L (8 steps, each ≤ M) |

The fast suite runs after P3.4 and P3.6, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| `backend` | an unknown key | the house's rule for a retired form |
| Paint.exe | left in `apps/` | `apps/` is live |
| old Runs' backend folders | left, `clean` lists them | nothing is deleted that a person made |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: the work dirs are written by P3.7's script alone, its dry run first, each file backed up.

## The ledger

| Source item | Home |
|---|---|
| design 16 P3.1–P3.8 | P3.1–P3.8 |
| Q3, Q5, Q6, Q10, Q23 | the gate |
| I-162 | P3.8: closed as moot |
| I-148 | P3.8: closed (one source, `stats/`) |
| I-185, I-195, I-200's Paint parts | P3.8: reworded for mpl only |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-01: built but P3.7's write. P3.1 `a0899ce`, P3.2 `b323977`, P3.3 `21d48a4`, P3.5 `10367ed` (before P3.4), P3.4 `7679890`, P3.6 `f549f18`, P3.8 `1d3d8af`; the slow tests P3.3–P3.4 missed `da0dfdb`. P3.7: `forge/rewrites/mpl_only.py`, dry run `20261201-124551` (355 files in the first work dir, none in the second); **⏸ the real write waits for the developer's word.** Round's end: fast suite 2987 passed, 3 skipped (test_docs aside); test_docs 5 failed, the stable pages naming what this round deleted (a crystallise is the developer's to order); slow suite 119 passed, 5 failed, all stale expectations of P3.3–P3.4, fixed and then 5 passed. Lint and types clean. Left for the developer: `Paint.exe` in Himinbjorg's `apps/`. Deviations in [Implementation_Notes.md](Implementation_Notes.md), open questions in [Implementation_Issues.md](Implementation_Issues.md).
