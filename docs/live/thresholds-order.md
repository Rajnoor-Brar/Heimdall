---
id: live-thresholds-order
summary: A [ranking].thresholds pair whose good is past its bad for the metric's polarity is refused when the file is read.
affects: ranking
issue: I-158
---

# Thresholds in their polarity's order (live)

## Now holds

- `[ranking].thresholds` is checked against each metric's polarity when the file is read (`config_check.ranking_rules`). Good must sit before bad on the oriented scale: good < bad for Lower the Better, Target One and Target Zero (whose thresholds are already distances), and good > bad for Higher the Better. A log-scale metric's pair must also be above 0.
- A reversed pair is refused: `thresholds of 'chi2_ndf' are reversed: good is past bad for Lower the Better`, with the swapped pair as the hint. A descriptor has no cost, so its pair is not checked.
- Every registry pair is in order.

## No longer holds

- `thresholds = { chi2_ndf = [5.0, 1.5] }` was taken without a word, and a χ²/ndf of 50 cost 0 and ranked first.

## Decisions

- **V438** A reversed thresholds pair is refused, not warned about: no study means a pair the wrong way round, and a warning scrolls past a cost that turns the ranking upside down.

## Stable pages need

- `ranking` § the `[ranking]` keys: thresholds are `[good, bad]` in the metric's polarity's order, and a reversed pair is refused.
