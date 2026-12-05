"""The ranking's chain (design 20 § The chain; round 42 S-10): a stat set's values through four steps, each a mean
of `means.REGISTRY` with its weights.

    v[p,o,m] --cost--> c[p,o,m] --over_metrics--> C[p,o,k] --over_categories--> L[p,o] --over_objects--> L[p]

- `cost` (`[ranking] cost`, "thresholds"): a metric's value as a cost, an observable's points the pool where a cost is
  pool-dependent (median, mad, minmax), as a page's curves were.
- `over_metrics` ("rms"): within a category, each metric weighted by `[ranking] metrics` (times CRITIC's with
  `weights_by = "critic"`).
- `over_categories` ("rms"): each category weighted by `category_weights` (1).
- `over_objects` ("rms"; `over_pages` is read as it, said once): each observable weighted by the set's `objects` and its
  groups (a group's weight split among its members, A6: no over-groups step), else `[ranking] weights` globs; divided,
  with `objects_by = "decorrelated"`, by its summed |ρ| (Spearman, over points) with the others. Manual × automatic.

The defaults reproduce the ranking before round 42 to the last bit: where a step is "rms" with unit weights it is computed
in that ranking's own order of operations (a vectorised sum rounds differently), any other mean by `means.evaluate`.
Priors (`priors`) and stratum weights (`stratum_weights`) weigh points where points are averaged, the marginals, never a
point's own loss; debiased values (`debias`) are shown beside the values, never in a cost (ranking.py).
"""

from __future__ import annotations

import math

import numpy as np

from . import means, metrics

#: The chain's keys of [ranking] (round 42), each checked by settings_of.
KEYS = ("over_metrics", "over_categories", "over_objects", "category_weights", "priors", "stratum_weights", "objects_by",
        "debias")
OBJECTS_BY = ("equal", "decorrelated")
STRATUM_WEIGHTS = ("peer", "points")


#: A metric's expectation under a true curve, where it is fixed (`debias = true`): χ²/ndf is 1, a pull 0. The log
#: deviations' noise floor depends on the curve's own errors and is not here (Issues).
NULLS = {"chi2_ndf": 1.0, "chi2_sigma": 0.0, "tail_excess_sigma": 0.0}


def debiased(values: dict) -> dict:
    """`debias = true`: each value of `values` ({metric: value}) whose metric has a fixed null, less it. Shown beside
    the values; never in a cost (the thresholds already absorb the null, V254)."""
    return {name: v - NULLS[name] for name, v in values.items() if name in NULLS and v == v}


def _rms(pairs) -> float:
    """√(Σ w·c² / Σ w) over (w, c) in order: the ranking's own arithmetic, so the default chain is bit for bit today's."""
    return math.sqrt(sum(w * c * c for w, c in pairs) / sum(w for w, _ in pairs))


def over_metrics(by_category: dict, name: str) -> dict:
    """C[k]: each category's metric costs [(w, c)] by the mean `name`."""
    if name == "rms":
        return {k: _rms(v) for k, v in by_category.items()}
    return {k: means.evaluate(name, [c for _, c in v], [w for w, _ in v]) for k, v in by_category.items()}


def over_categories(categories: dict, name: str, weights: dict) -> float:
    """L[p,o]: an observable's category costs by the mean `name`, each category weighted by `weights` (1 when absent)."""
    if not categories:
        return math.nan
    given = [float(weights.get(k, 1.0)) for k in categories]
    if name == "rms" and all(w == 1.0 for w in given):
        return math.sqrt(sum(v * v for v in categories.values()) / len(categories))
    if name == "rms":
        return _rms(list(zip(given, categories.values())))
    return means.evaluate(name, list(categories.values()), given)


def fill(obs: list, st, cost_column, critic) -> dict:
    """Every observation's metric costs, categories and loss, by the chain's first three steps; the metric weights used
    (CRITIC's laid over them with weights_by = "critic"). `cost_column(name, group, st)` is a metric's costs over one
    observable's points; `critic(obs, names)` CRITIC's weights."""
    names = list(st.metrics)
    pools: dict = {}
    for o in obs:
        pools.setdefault((o.cell, o.page), []).append(o)
    for group in pools.values():
        for name in names:
            for o, c in zip(group, cost_column(name, group, st)):
                o.cost[name] = c
    weights = dict(st.metrics)
    if st.weights_by == "critic":
        learned = critic(obs, names)
        weights = {n: weights[n] * learned[n] for n in names}
    for o in obs:
        by_category: dict = {}
        for name in names:
            c = o.cost[name]
            if not math.isnan(c) and weights[name] > 0:
                by_category.setdefault(metrics.REGISTRY[name].category, []).append((weights[name], c))
        o.categories = over_metrics(by_category, st.over_metrics)
        o.loss = over_categories(o.categories, st.over_categories, st.category_weights)
    return weights


def decorrelated(obs: list) -> dict:
    """`objects_by = "decorrelated"`: each observable's factor, 1 / Σ_{o' ≠ o} |ρ(o, o')|, ρ Spearman's between two
    observables' losses over the points that have both (at least three); 1 where an observable has no partner. An
    observable that says what the others say counts less."""
    table: dict = {}
    for o in obs:
        if o.loss == o.loss:
            table.setdefault(o.page, {})[o.point] = o.loss
    pages = list(table)
    out = {}
    for a in pages:
        total, partners = 0.0, 0
        for b in pages:
            if a == b:
                continue
            shared = [p for p in table[a] if p in table[b]]
            if len(shared) < 3:
                continue
            x = np.argsort(np.argsort([table[a][p] for p in shared])).astype(float)
            y = np.argsort(np.argsort([table[b][p] for p in shared])).astype(float)
            if x.std() == 0 or y.std() == 0:
                continue
            total += abs(float(np.corrcoef(x, y)[0, 1]))
            partners += 1
        out[a] = 1.0 / total if partners and total > 0 else 1.0
    return out


def point_loss(good: list, st) -> float:
    """L[p]: a point's observable losses by `over_objects`, each weighted by its observable's weight."""
    return means.evaluate(st.over_objects, [o.loss for o in good], [o.weight for o in good])


def point_weight(values: dict, priors: dict) -> float:
    """A point's prior: the product over `priors` ({quantity: {tag: w}}) of its values' weights (1 where unnamed)."""
    out = 1.0
    for quantity, table in (priors or {}).items():
        out *= float(table.get(str(values.get(quantity)), 1.0))
    return out


def rank(rows: list[dict], settings=None, page_weights: dict | None = None, values: dict | None = None):
    """A set's rows ranked by the chain: `ranking.rank`, whose costs and losses are this module's."""
    from . import ranking
    return ranking.rank(rows, settings, page_weights, values)
