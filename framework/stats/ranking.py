"""One job: a stat set's rows in, each point's loss and rank out (round 42: the chain). No files, no drawing.

A row is a point's on one observable (stats/table.py's set rows), with the metric columns; its `stratum` is its point's
stratum when the set ranks `within`, a leaderboard each. Each observation's loss is the chain's (stats/chain.py: cost →
over_metrics → over_categories), a point's the `over_objects` mean of its observables' (rms by default), each weighted.
Then the gates, the order and the ties (stats/order.py), or another aggregator (stats/aggregate.py); the marginals and
the baseline (stats/analyses/); and the record of how (stats/method.py), with the settings' sources (stats/settings.py).
Lower is better throughout. `rank` returns the order and a `Method`: what was applied, and where each choice came from.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import chain, means, metrics, presets

# Re-exported: callers read these as ranking.<name> (round 42 P4.4 cut ranking.py; each lives where its line says).
from .settings import Settings, overlaid, settings_of  # noqa: F401  the settings
from .chain import costs, critic_weights, observations, page_weight  # noqa: F401  the chain
from .aggregate import chi2_p, null_p  # noqa: F401  the nulls
from .method import (BOARD_HEADERS, MARGINAL_HEADERS, SAME_AS_BEST, SOURCES, Choice, Method, pages_stage,  # noqa: F401
                     separated, stages)
from .order import gated, ordered  # noqa: F401  the order
from .aggregate import aggregated  # noqa: F401
from .analyses.marginals import DELTA, Marginal, key_metrics, marginals, varied  # noqa: F401
from .analyses.best_by_value import BEST_COLUMNS, best_by_value  # noqa: F401  the analyses (P5.1 their registry)
from .analyses.observables import PAGE_COLUMNS, page_board, page_marginals, pages_of  # noqa: F401
from .analyses.baseline import Baseline, baseline  # noqa: F401
from .analyses.head_to_head import head_to_head, matched_pages  # noqa: F401


@dataclass(kw_only=True)
class PointLoss:
    stratum: str
    point: str
    loss: float = math.nan                            # NaN: no scored page
    rank: int | None = None                           # None: vetoed, or no loss
    vetoed: bool = False
    failed_pages: int = 0                             # its pages that fail a gate (or are above veto_loss)
    gate_reason: str = ""                             # which gates, on how many pages, the largest value
    worst_page: str = ""
    worst_loss: float = math.nan
    categories: dict = field(default_factory=dict)    # category → RMS over pages of its cost
    shares: dict = field(default_factory=dict)        # category → its share of the squared loss
    pages: dict = field(default_factory=dict)         # page → loss
    values: dict = field(default_factory=dict)        # metric → median over its pages of its value, for default and shown metrics
    dominated: bool | None = None
    n_pages: int = 0                                  # the observables it is ranked over (coverage any, A8) …
    of_pages: int = 0                                 # … of those its leaderboard holds: short of them, it is marked
    debiased: dict = field(default_factory=dict)      # metric → its value less its null (`debias = true`): shown, never a cost


@dataclass(kw_only=True)
class Ranking:
    settings: Settings
    points: list                                      # PointLoss, in rank order
    strata: list                                       # the strata, in the rows' order
    flat: bool                                        # one order over every stratum, else an order a stratum
    method: Method
    weights: dict                                     # the metric weights used (CRITIC's when weights_by = "critic")
    notes: list = field(default_factory=list)
    marginals: list = field(default_factory=list)     # Marginal, when `values` is given
    baseline: object = None                           # Baseline, when settings.baseline is set and `values` given
    values: dict = field(default_factory=dict)        # {point: {quantity: value}}, as given: the leaderboard's quantity columns
    observations: list = field(default_factory=list, repr=False)   # the chain's Obs, as rank left them (stats/explorer)

    def of(self, stratum: str | None = None) -> list[PointLoss]:
        """A stratum's points in order; every point when `stratum` is None."""
        return [p for p in self.points if stratum is None or p.stratum == stratum]


#: The metrics a point's `values` tell: those scored by default and those shown.
TOLD = tuple(n for n, m in metrics.REGISTRY.items() if n in presets.ranking_metrics() or m.shown)


def median(values) -> float:
    have = [float(v) for v in values if v is not None and v == v]
    return float(np.median(have)) if have else math.nan


def rank(rows: list[dict], settings: Settings | None = None, page_weights: dict | None = None, values: dict | None = None) -> Ranking:
    """Rank the points of a table's rows: see the module note. `page_weights` is {page: weight} from the figures; `values`
    {point: {quantity: value}}, for the marginals and the baseline."""
    st = settings or settings_of()
    obs = observations(rows, st, page_weights)
    used = costs(obs, st)
    if st.objects_by == "decorrelated":                 # automatic × manual, an observable's weight (A7)
        factor = chain.decorrelated(obs)
        for o in obs:
            o.weight *= factor.get(o.page, 1.0)
    groups: dict = {}
    for o in obs:
        groups.setdefault((o.stratum, o.point), []).append(o)
    shown = dict.fromkeys((*TOLD, *st.metrics, *(n for r in rows[:1] for n in r if n in metrics.REGISTRY)))
    out = []
    for (stratum, point), group in groups.items():
        good = [o for o in group if not math.isnan(o.loss)]
        ps = PointLoss(stratum=stratum, point=point, n_pages=len(good), pages={o.page: o.loss for o in good},
                       values={name: median([o.row.get(name, math.nan) for o in group]) for name in shown})
        if st.debias:
            ps.debiased = chain.debiased(ps.values)
        if good:
            ps.loss = chain.point_loss(good, st)
            worst = max(good, key=lambda o: o.loss)
            ps.worst_page, ps.worst_loss = worst.page, worst.loss
            for p in metrics.CATEGORIES:
                have = [(o.categories[p], o.weight) for o in good if p in o.categories]
                if have:
                    ps.categories[p] = means.power_mean([v for v, _ in have], [w for _, w in have], 2.0)
            total = sum(v * v for v in ps.categories.values())
            ps.shares = {p: (v * v / total if total else 0.0) for p, v in ps.categories.items()}
        out.append(ps)
    held: dict = {}
    for o in obs:
        held.setdefault(o.stratum, set()).add(o.page)
    for ps in out:
        ps.of_pages = len(held.get(ps.stratum, ()))
    result = Ranking(settings=st, points=out, strata=list(dict.fromkeys(r["stratum"] for r in rows)), flat=True, method=Method(),
                     weights=used, values=dict(values or {}), observations=obs)
    if st.aggregate != "rms":
        aggregated(result, obs, groups)
    if st.dominated:                                    # not in the categories' first front (analyses.pareto)
        from .analyses import pareto
        pareto.mark(result)
    gates = gated(result, obs, groups)
    order = ordered(result, obs)
    marginal_stage = ()
    if values:
        result.marginals, marginal_stage = marginals(result.points, values, st)
        if st.baseline:
            result.baseline = baseline(result, values)
    result.method = Method(gates=gates, order=order, pages=pages_stage(rows, obs, st, page_weights), marginals=marginal_stage,
                           **stages(result, rows, obs))
    return result
