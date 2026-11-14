# Implementation round 02: scoring — Target Zero, the trim's floor, a key-metrics table

Status: planned 2026-11-14 against `e6c695a`. Implemented 2026-11-14, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 02](../../design_plans/02_scoring/00_Plan.md), with its [Functional](../../design_plans/02_scoring/Functional.md) (what a reader sees; not restated here) and [Design](../../design_plans/02_scoring/Design.md). Where this file and a design file disagree, this file is the later decision, and [Found while planning](#found-while-planning-verified-at-e6c695a) says why.

The implementing agent cannot ask. Every decision is below. A surprise is handled by the [stop rule](#when-something-does-not-fit).

**Read in this order:** this file, then the phase file of the step in hand.

## The gate

| # | Question | Decided |
|---|---|---|
| Q5.3 | the polarity names | Lower the Better, Higher the Better, Target One, Target Zero (new), Descriptor. `pull_autocorr` is Target Zero; `chi2_sigma` is Lower the Better, no floor (2026-11-13) |
| Q5.2 | the trim's floor | `[ranking].trim_min = 5`: below five values nothing is trimmed, and the record says so (2026-11-13) |
| A1 | approval of design plan 02 | yes (2026-11-14) |

**Assumptions that stand:**
1. A metric's computed value, `statistics.csv`'s columns, identities and gates do not change. Only orientation, scoring and what is shown change.
2. Every re-ranked older Run uses today's polarity and `trim_min` (V282). Marginals of 3–4 strata change for every Run: that is Q5.2's intent, and the live doc says so.
3. No work dir is written. The probe after the round copies a Run into `forge/scratch/`.

## Found while planning (verified at `e6c695a`)

- **The polarity is read in more places than the design lists.** Beyond `GLYPH`, `ASCII` and `PHRASE`:
  - `bars._distance` (`plot/figures/bars.py:323-331`) orients a value for the per-metric rankings on its own: `-value` for higher, `|log10|` for one, else the value. A Target Zero metric would rank its most negative value first. → 1.1 makes it call `Metric.oriented` for every scored polarity, so there is one orientation.
  - `bars._ranking` (`:386-387`) words the order: "highest first" or "lowest first". → it gains "closest to 0 first".
  - `stats/table.py:104` writes `metrics.PHRASE[m.polarity]` into the sidecar; `runner/house.py:210` (`heimdall explain metric …`) prints it; `rankcmd.glyphs` (`rankcmd.py:122-126`) returns a polarity-keyed table, read at `:232`. → all move to the metric's own (1.2).
  - `report.py`, `typeset.py` and `webpage.py` do **not** read `GLYPH` or `PHRASE`: they draw the strings the model holds. The design's file list for 1.2 shrinks.
- **The signed `lower` metrics are the two the design names.** Read at `e6c695a`: `tilt` and `log_yield_ratio` return `abs(…)` (`metrics.py:268, 239`); `pull_autocorr` returns a signed ratio (`:407`); `chi2_sigma` returns the Wilson–Hilferty z (`:338`), signed. The registry test of 1.1 checks the rest by measurement.
- **`trim_count`'s n is not always "peer groups".** For the effect E it is the strata matched (`ranking.py:911-912`); for the level M it is the slice's points (`:913`); for `vs_best` the shared strata (`:935`). → the record's sentence names what n counts (R4).
- **`[ranking]`'s keys are a fixed list** (`ranking.py:74`) and `trim` is validated at `:118-120`. → `trim_min` joins both. The schema's key is `[ranking.trim]` at `framework/schema/run.toml:1161`; `trim_min` goes after it.
- **A test pins today's rule:** `tests/runner/test_stats_ranking.py:405` asserts four strata give `g == 1`. Under `trim_min = 5` they give 0. → 2.1 changes that test with the change, as a fixture change with its test (invariants), and the log says so.
- **The marginals' "Made by" comes from the method record** (`ranking.Method.made_by`, `ranking.py:421`; kinds at `:433-440`). The key-metrics table's sentence goes through the same record (R6), so the transparency rule holds (every shown number says how it was made).
- **There is no `summary_model` marginal hook:** the marginals are drawn by `bars._marginals` (`bars.py:734-759`), called from `summary_model` (`:858`). The table goes in `_marginals`, after each marginal's `_made(...)`.
- **The summary's metric-values shading is `_fraction(name, st, "cost", found)` with `_shade`** (`bars.py:266, 261, 621-628`). 3.1 reuses both.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | the fast suite's counts written down (no statistics fixture is on disk: the tests build their tables in code) | none | XS |
| 1 | [Target Zero and the floor](P1_polarity.md) | `excess(-0.9) == excess(0.9)` for `pull_autocorr`; one orientation in the code; the five names shown | 0 | S, 1.1–1.2 |
| 2 | [`trim_min`](P2_trim_min.md) | 3–4 values untrimmed and said; `trim_min = 0` is today's numbers | 0 | XS, 2.1 |
| 3 | [Key metrics](P3_key_metrics.md) | the table under each marginal in PDF, HTML, the report and `rank --detail`; the live doc; the full suite; the probe | 1.2, 2.1 | S, 3.1–3.2 |

Frontier: 1.1 → 1.2 → 2.1 → 3.1 → 3.2, one at a time (1 and 2 both edit `stats/ranking.py`).

**Milestones.** None mid-round. The round ends at 3.2 with its report.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The message ends with the model's `Co-Authored-By:` line.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **A golden text or a pinned number that changes** is changed in the step that changes it, and the log names it with the before and after.
- **The live doc** is `docs/live/grand-ranking-choices.md` (it owns the ranking's choices until I-152 crystallises them). Each step adds its decisions there, in its own commit, with new `V` ids after the highest in `docs/` (`grep -rho 'V[0-9]\{3\}' docs | sort -u | tail -1`).
- **Mark the source** with ` · closed <step>` in the design file, in the same commit.
- **Write the log** in the phase file. Off-plan decisions to [Implementation_Notes](Implementation_Notes.md), open findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- A named check fails, and the fix is inside the step's files and scope: fix it, note it.
- Outside the step's scope, or it would change a decision here: do not build it. Write an Implementation_Issues entry (what failed, the output, what it blocks), mark the step `blocked`, go on with what it does not block.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The new polarity | `POLARITIES = ("lower", "higher", "one", "zero", "descriptor")`; `oriented` returns `abs(self._scaled(value))` for `zero`; `_edge` returns the threshold as given for `one` and `zero` | Design § Polarity |
| R2 | The floor | `Metric.floor: float \| None = 0.0`; a `floor` other than 0.0 on a polarity other than `lower` raises at import (a check over `REGISTRY` at module end); `chi2_sigma` has `floor=None` | Design |
| R3 | Names and glyphs | functions of the metric: `metrics.glyph(m, ascii=False)`, `metrics.phrase(m)`, `metrics.shown_name(m)`. Glyphs: ↓0 / ↓ / ↑ / →1 / →0 / ○; ASCII `[v0]` / `[v]` / `[^]` / `[=1]` / `[=0]` / `[o]`. The dicts `GLYPH`, `ASCII`, `PHRASE` are deleted, and `bars.LEGEND` lists the six forms with their names | Functional §1; a lower metric has two forms |
| R4 | The record's sentence when the floor trims nothing | the marginal's record gains a Choice `trim_min` (value, source, "fewer values than this and nothing is trimmed"); a marginal row with `g == 0` because `n < trim_min` reads `not trimmed: <n> <what>, fewer than trim_min = <m>`, `<what>` being `strata` for E and `vs best`, `points` for the level | n counts different things (Found while planning) |
| R5 | One orientation | `bars._distance` returns `Metric.oriented(value)` for every polarity but `descriptor` (which returns the value, as today's `else` branch does); `+inf` from `oriented` is returned as None, as today's `one` branch does for m ≤ 0 | two copies of one rule drift |
| R6 | The key-metrics "Made by" | `Method.made_by("key_metrics", metrics=names, quantity=q)` returns the record's metric lines for `names` plus one fixed sentence held in the record's marginals stage: "the median over this value's points of each point's median over its pages; a plain level, not matched against peers as the marginal above is" | the transparency rule: the engine's record renders it |
| R7 | Which metrics are columns | the metrics `names` of the leaderboard's "Metric values" (`bars._leaderboard`), in that order | one column set across the summary |
| R8 | The terminal | `heimdall rank --detail` prints the table under each marginal with `rankcmd._grid`; `rank --json` adds `key_metrics: {value: {metric: number\|null}}` to each marginal | Design's log, and V287 (non-finite as null) |
| R9 | Where the data comes from | the rows `summary_model` already has (one dict per page per point): per point, the median over its pages per metric; then the median over the value's points, the value read from `ranked.values` | no second ranking and no second read |

## Always / Never

- **Always:** the method record names the polarity, the floor where one applies, and the trim rule as applied; a registry test holds every metric's polarity and floor.
- **Never:** a change to a metric's computed value; prose that restates a rule the record holds; a `heimdall rank --trim-min` flag (not asked: `[ranking].trim_min` and `--set` reach it).

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | (log only) |
| 1.1 | done | 2501963 |
| 1.2 | done | 553575a |
| 2.1 | done | 8acf91f |
| 3.1 | done | 94f8f02 |
| 3.2 | done | 01957fe, and the report's commit |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | the five names, glyphs and ASCII forms | 1.2 |
| Functional §1 | Target Zero scored on \|value\|; `pull_autocorr` | 1.1 |
| Functional §1 | older Runs re-ranked | the live doc (1.2), and the probe (3.2) |
| Functional §2 | `trim_min`, its sentence, `trim_min = 0` | 2.1 |
| Functional §3 | the key-metrics table in PDF, HTML, report, `--detail` | 3.1 |
| Design § Polarity | the registry test | 1.1 |
| Design § What this does not touch | gates compare the value | 1.1's log confirms by reading `ranking.py`'s gate test |
| Implementation § Probe | re-rank a copy of a real Run | 3.2 |
| Implementation § full suite | fast, then slow | 3.2 |
