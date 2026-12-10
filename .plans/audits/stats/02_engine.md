# 02 · The engine

## E1

**The aggregation chain is fixed but for its last step.** · P2 · confirmed

`ranking.costs` (`ranking.py:332-358`): a category is the weighted RMS of its metrics' costs, a page the RMS over categories (formulas `CATEGORY_FORMULA`, `PAGE_FORMULA`, `:578-580`); only `over_pages` takes a mean from `means.MEANS_BY_NAME` (`:110`). `means.py` holds 20-odd means (power, Lehmer, log-sum-exp, trimmed, winsorized, Huber, Tukey, Hodges–Lehmann) that nothing but `over_pages` and `merge` reaches.
**Closed when:** every level of the chain names its mean and its weights, from the one registry, and the record says each.

## E2

**Rows of dicts, re-walked by every consumer.** · P2 · confirmed · overlaps I-156

`rank` takes `list[dict]` (`ranking.py:514`); `PointLoss.values` re-takes medians over rows (`:528-529`); marginals, best-by-value, page boards, landscapes and the summary's tables each walk rows or `PointLoss`es again; the summary's detail tables average with their own `_mean` (`summary_tables.py:91`, I-156). No consumer holds the natural array: points × objects × metrics.
**A user sees:** a number in a detail table that the leaderboard does not agree with (I-156). **A developer sees:** each new analysis is another walk, with its own NaN rules.
**Closed when:** one array (the cube) is the engine's input and every analysis reads it.

## E3

**A point missing an object averages over what it has.** · P2 · confirmed

`rank` takes a point's loss over its pages with a loss (`good`, `ranking.py:526-531`); `n_pages` is kept but never weighed. A point whose YODA lacks the hardest object, or whose page the engine refused, is averaged without it.
**A user sees:** a point that failed on the hardest observable ranked above one that was measured on it.
**Closed when:** coverage is a declared policy (common objects only, a cost for a missing one, or out), and the record says which.

## E4

**Curve-reference pages are dropped wholesale when any data page exists.** · P3 · confirmed

`ranking.observations` (`ranking.py:242-244`): a page with a reference curve is left out whenever some page is against data. Reasonable as a rule, but it falls out of how the rows are made, not out of a declared reference per object.
**Closed when:** each object's reference is declared and resolved (C3), so the rule is the user's.

## E5

**`ranking.py` holds seven jobs; overlay rows are dropped by a path prefix.** · P3 · confirmed

1230 lines: settings, costs, CRITIC, gates, order, aggregate alternatives, marginals, baseline, head to head, best by value, page boards, the method record. `statstable.write_set` drops overlay rows by `str(object).startswith("/overlay/")` (`statstable.py:306`).
**Closed when:** split by job (P3 of the design), the overlay question gone with pages.

## E6

**Known and open.** · P2 · confirmed

- **I-192:** `[stats] centres` is accepted and never reaches `tilt` or `log_ratio_roughness`: `table.py:109` passes no settings to `metrics.evaluate`.
- **I-156:** the detail tables' own mean (E2).
- **I-155:** the flat leaderboard by label (C3, C6).
- **I-154:** an errand's Run row counts vetoed points (`rankcmd.runs_of`).

Each is closed by the redesign's structure, or stays an issue if the design is not built: the ledger of the round says which.
