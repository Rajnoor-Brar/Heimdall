# 02 · Scoring: polarity, the trim's floor, a key-metrics table

Stage 2, design plan. Source: audit [05 §5e, §5c](../../Audit/05_Stats_Report_Content.md), answered 2026-11-13 (Q5.2, Q5.3). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## Vetting

- **5e is a defect in today's scores, not a wish.** Confirmed by reading: a `lower` metric's oriented value is the value itself (`metrics.py:146-153`), so the most negative value is the best. Of the 23 scored metrics, two are signed:
  - `pull_autocorr` (`metrics.py:397, 662`), whose own note says "near 0 for scatter". At −0.9 the pulls alternate sign bin by bin, which points to a binning or correlation defect, and it scores as perfect.
  - `chi2_sigma` (`metrics.py:329, 616`): a curve closer to its data than its errors allow.

  The rest are absolute values or bounded at 0 (`log_yield_ratio`, `tilt` and `tail_excess_sigma` are |…|; `tail_nonlinearity` is 1 − R²). **Useful: high. Cost: XS–S.**
- **5c's floor:** `trim_count` trims at least one value from each end once n ≥ 3 (`means.py:210-212`). Three peer groups keep one value, so the "trimmed mean" is then a median of one. **`trim_min = 5` costs a line and a record sentence.** Useful on every small sweep.
- **5c's key-metrics table:** useful, medium. It shows each value's typical metrics beside its marginal, so a reader sees why the marginal says what it says. Cost S, if it is an item of the summary's model, which the three renderers draw generically (the HTML page and the report read items by their fields, `webpage.py:11`).
- **What the user meets:** headers say Target Zero, Lower the Better (floor 0, or no floor), and so on, and never a bare glyph. Older Runs with a negative `pull_autocorr` rank lower than before; the round's record says so.
- **Verdict: build, early.** It is small, and it corrects a number. 05's headers build on its names.

## Decisions taken (from the audit's gate)

| Id | Decision |
|---|---|
| Q5.3 | **Polarities shown as Lower the Better, Higher the Better, Target One, Target Zero (new), Descriptor.** `pull_autocorr` becomes Target Zero. `chi2_sigma` stays Lower the Better, "no floor" |
| Q5.2 | **`[ranking].trim_min = 5`:** below five peer groups nothing is trimmed, and the record says so |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| How a `lower` metric says its floor | a field `floor: float \| None`, 0.0 by default; `chi2_sigma` sets `None` | one field, with a test that checks it against measured values |
| `pull_autocorr`'s thresholds under Target Zero | unchanged, (0.35, 0.8), on \|ρ\| | its `why` gives a null distribution symmetric about 0 (σ = 0.16) |
| `heimdall rank --trim-min` | not added | not asked; `[ranking].trim_min` and `--set` reach it |
| The key-metrics table in the terminal | under `heimdall rank --detail` only | the default terminal view stays short |
| The table's cells | the median over the value's points of each point's own median over its pages, shaded by cost | the audit's proposal; it is a plain level, so its "Made by" says it is not matched |

## Not yet specified

- None that is a question.

## Always / Never

- **Always:** the method record names the polarity and the trim rule as applied (V281); a registry test holds every metric's polarity and floor.
- **Never:** prose that restates a rule the record holds; a change to a metric's value (only how it is oriented and scored changes).

## Phases

| Phase | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | Target Zero; `floor`; the names shown | the registry test passes; `pull_autocorr = -0.9` costs as much as `0.9` | none | S |
| P2 | `trim_min` | three peer groups give an untrimmed mean, and the record says so | none | XS |
| P3 | the key-metrics table | a summary of the fixture Run shows the table under each marginal, in PDF, HTML and the report | P1 | S |

## Progress

| Phase | Status |
|---|---|
| P1 | not started |
| P2 | not started |
| P3 | not started |
