# 03 · What is not there

Additions, each measured against the research note (`.plans/Stat_metrics.md`) and the developer's list: metrics, means, visualisations, rankings, marginals, profiling, correlations, biasing and weighting. Only what a sweep study would use; the note's Bayesian calibration, eigentunes, differentiable pipelines and kernel two-sample tests are out of scope (no surrogate model exists here).

## G1

**No correlations.** Metric × metric (Spearman over (point, object) observations) would show which defaults say the same thing (the note: correlated metrics triple-count a defect). Object × object (over points, of each object's loss) would show redundant observables: 30 near-identical jet spectra outweigh one multiplicity. Quantity × metric would show which parameter drives which defect (a PDF driving `tilt`).

## G2

**No sensitivity.** Which quantities matter (the share of ln-loss variance each explains, and each pair's interaction), and which objects constrain which quantity (an object × quantity matrix of effect sizes). Marginals give each value's effect; nothing says "this quantity explains 70 % of the spread, that one 2 %", or "d05 is the only observable that sees `pdf`".

## G3

**No robustness.** The leaderboard is a point estimate. Nothing says whether rank 1 and rank 3 differ beyond the choice of objects (bootstrap over objects → a rank interval), beyond the method's choices (RMS vs mean vs max over objects, thresholds × 0.5 and × 2 → Kendall τ between orders), or beyond the winner's curse (the best of many noisy points is optimistic).

## G4

**Profiles of the loss alone.** `stats/landscape.py` profiles the loss over pairs (best, mean, worst). Not a metric, not a category, not one quantity alone as its own view, not conditioned (`energy = 18` only).

## G5

**Weights a page and a metric.** Today: a metric's weight, a page's (`[ranking].weights` by object glob, a figure's `weight`), CRITIC over metrics. Missing:
- **Observable groups:** a group's weight shared by its members, so 30 spectra of one kind weigh as one group (as categories do for metrics, V278).
- **Regions:** a bin range of an object weighted (the peak, a tail), or cut.
- **De-duplication:** an object's weight lowered by its correlation with others (G1).
- **Strata in marginals:** each peer group counts once; a weighting of values (a prior over a quantity) is not offered.

Debiasing, the other sense of "biasing": a metric's expectation under a true curve is not 0 (χ²/ndf → 1, `log_dev` → the noise floor). Thresholds absorb it (V254), so it is mute in the cost, but a "Metric values" table shows the raw value. Offered as an opt-in column (value less its null expectation), not as a cost change.

## G6

**No ensemble stage.** The points themselves are an ensemble on each object: band depth (MBD) says which point's curve is an outlier among its peers with no reference; `consensus_dev` is the one pool metric and pools by page (C4).

## G7

**Views.** Bar graphs a plot page (`bars_page.py`) and the landscape. Not drawn: marginal effects with their SE (a forest plot), rank intervals (a caterpillar), the correlation matrices (heat maps), sensitivity (an object × quantity heat map), a parallel-coordinates of the top points across categories, a Pareto scatter of two categories, a metric's distribution over points.

## G8

**Pareto is a flag; p-value fusion is Fisher.** `dominated = true` marks dominated points (`ranking._dominated`) but lists no front. `aggregate = "fisher"` alone fuses p-values, which overstates under correlated objects; Cauchy combination (CCT) and Tippett (min-p) are the note's correlation-safe pair.
