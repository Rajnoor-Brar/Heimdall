# Round 32: the canonical nine

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16's catalogue](../../design_plans/16_mpl_only/P7_catalogue.md) (Q18's picks), against `909c126`. The shared rules are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No step pauses.

## The gate

- **Q18.** The first picks: C1–C9, R1, F1, F5, H6.
- **Q7, Q20.** `best` is matplotlib's; the metrics keep Paint's averaged errors.

**Assumptions written for this round** (not asked at design 16's gates; the developer corrects any before the order to build, else they stand):
1. **Canonical means on by default** where it only adds truth to a page: C1 (`split`), C2, C4 (`label`), C5, C9. Every page with a `stat` source, asymmetric errors, a shared power of ten or a ratio pad changes once; `changed.txt` lists them.
2. **C7 is off by default** (`none`): a sweep of 30 curves would print 30 counts at each end. On by `axes.x.flow`.
3. **C6's choices for the statistics** are `false`, `area` and `data` only: `reference` is the data in a metric, and `first` makes a metric depend on one bin.
4. **C8 adds the palettes; the default stays `distinct`.** `distinct` already starts with Okabe–Ito's colours; moving every page's colours is a choice for the developer, not a canonical fix.
5. **C3 is off by default** (`show = false`): pages already carry seven title slots, and the block would crowd a corner the legend may hold.

## Found while planning (at `909c126`)

- **Y titles are aligned only with a fixed offset** (`mpl/backend.py:398-399`); C5 makes it always.
- **`curves.normalise`** takes `"area"` or `false` (`run.toml:1015-1020`); `[stats.normalise]` the same (`:1103-1106`).
- **`distinct`** (`framework/plot/palettes.toml:10`) is Okabe–Ito's strongest, then Tol's darker.
- **`_overflow_marks`** (`backend.py:847`) marks a bin past an explicit y end; it is not C7's flow.
- **Rivet's `AnalysisLoader.getAnalysis(name)`** gives `summary`, `inspireId`, `experiment`, `allowedEnergies` (probed 2026-11-30).
- **YODA's flow bins** come through `bins(True)` of a `BinnedHisto1D`; reference `Estimate1D`s carry `stat` and `sys` sources through `errDownUp(source)` (probed 2026-11-30).

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P7a](P7a.md) | C1–C9 | each step's check; untouched pages byte-identical | round 31 | L (9 steps, each ≤ M) |

The fast suite runs at the phase's end, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| canonical defaults | on, but C3 and C7 | assumptions 1, 2, 5 |
| default palette | `distinct` kept | assumption 4 |
| statistics' errors | the average, unchanged | Q20 |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: an existing page changes only where a step or an assumption says it does, and `changed.txt` (scratch) lists it.

## The ledger

| Source item | Home |
|---|---|
| catalogue C1–C9 | P7a.1–P7a.9 |
| C10 | rounds 27 and 28 |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-02: built on the developer's order (rounds to 35, no pause), committed as `6bf28e7`. The whole suite at `6bf28e7`: 11 failed, 4011 passed, 3 skipped. Seven are the known failures: the six palette floors and the flaky `test_the_runs_together_by_their_marks`. The other four (`test_a_curve_with_an_infinite_number_is_drawn_not_a_crash`, `test_the_suffix_picks_the_codec[e.hepmc.gz]`, `test_a_point_run_as_a_job_equals_the_same_point_run_here`, `test_detach_returns_once_started_and_watch_follows_it_to_its_verdict`) failed because short pytest sessions I ran in the main checkout during the suite wiped the shared basetemp. Run alone at `6bf28e7`, all five cases pass. The copy: every drawn page changed (C9's metadata), seen by eye unchanged in drawing.
