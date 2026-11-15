# 04 · Statistics: the profile, skipping what has not changed, and the store

Stage 2, design plan. Source: audit [06](../../Audit/06_Stats_Efficiency.md), answered 2026-11-13 (Q6.1, Q6.2, and the policy decided with Q1.1). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## Vetting

- **The profile: do it here.** The audit could not, since its machine had no stack. This one has the stack, Paint and a real study's work dir. It is a measurement: no code is changed, and it writes only to `forge/scratch/`. **Useful: high,** because every fix and the store's shape depend on where the seconds actually go.
- **Skip measuring when nothing changed: build it.** Its rule was decided on 2026-11-13. Its cost is small, because the plot stage already stamps derived files by sha256 (`plot.py:357-372`, `:398-420`). The design below keys the skip on **what Paint measured**, not on a list of which page keys feed the numbers. That is simpler and cannot go stale: `<page>.toml.stats.json` already reflects voiding, alignment, normalisation and the x span. **Useful: high** for the common case, a redraw after a change of style.
- **The fixes (H1–H9): wait for the profile,** as the prompt asks ("Wait for my OK before you change anything").
- **A statistics store or database: fog until the profile.** If Paint, the bar graphs or pdflatex take the time, a store of metric values saves nothing. The audit showed why the key must be the curve's content and not the point's name, since rows are per page and curve (06, "What is not").
- **Order:** before 05's renderer change, because replacing `paper.py` moves the summary's cost, and a profile taken after that would measure something else.

## Decisions taken

| Id | Decision |
|---|---|
| Q6.1, Q6.2 (changed) | **Runs on this machine may be used as evidence.** The profile runs on a copy in scratch |
| with Q1.1 | **A drawing never clears statistics files it does not remake,** and **skips measuring when nothing that feeds the numbers changed** |
| — | **The store's shape is decided after the profile** |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| The skip's key | the sha256 of the set's pages' `stats.json` files, plus `[stats]`, `[ranking]`, the formats, and a digest of the code that computes and draws the numbers | Paint's measured bins are the numbers' whole input from the pages. Listing the page keys that matter would be a second copy of Paint's rules |
| Paint still runs on a skip | yes: it draws the pages, and measuring is a by-product of the same pass | the skip saves the Python metrics, the ranking, the bar graphs and the summary |
| The code digest | of `framework/stats/*.py` and the summary's drawing modules, computed once per command | a change of a metric's code must remeasure |
| `--stats-only` on a skip | still measures | it is asked for by name |
| A way to force it | `heimdall plot … --restat` | rare, and cheap to offer |

## Not yet specified

- **P3 (fixes):** fog. Each fix is a question for the developer, with its measured saving, once P1 reports.
- **P4 (store):** fog. Its two questions are already precise: what share of a stats run is the metric functions, and how many (page, curve) pairs have the same measured bins in two sets (the store's hit rate). P1 answers both.

## Always / Never

- **Always:** a fix is accepted only if every `statistics.csv` and sidecar is unchanged byte for byte; go light (`taskset -c 0-5 nice -n 10`); probes on a copy in `forge/scratch/`.
- **Never:** a change of code in P1; a write into a work dir; a store keyed by a point's name.

## Phases

| Phase | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | the profile and its report | the report holds the hotspots with timings, each duplication with `file:line`, and the fixes ranked by measured saving | none | a session, no code |
| P2 | skip when unchanged | a style-only redraw prints `stats: unchanged, kept` and leaves `statistics/` byte for byte; a changed YODA remeasures | none (it does not wait for P1) | S |
| P3 | the fixes the developer approves | each fix's saving measured, the CSVs byte for byte | P1, then the developer's OK | fog |
| P4 | the store, if the profile says it pays | its own design plan | P1 | fog |

## Progress

| Phase | Status |
|---|---|
| P1 | not started |
| P2 | not started |
| P3 | waits on P1 |
| P4 | waits on P1 |
