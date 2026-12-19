"""The null distributions and the other aggregators (round 42 P4.4, S-12): χ² and a gate metric's p-value under a true
curve (for `cost = "surprisal"` and the p-value aggregators), and `aggregate` = fisher, topsis, promethee, cct or tippett
(round 50 P4.3) in place of the chain's last step, each saying in its note what it costs."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np

from core.primitives.errors import HeimdallError

from .settings import NULLS, P_FLOOR

if TYPE_CHECKING:
    from .chain import Obs
    from .ranking import Ranking

def chi2_p(chi2: float, ndf: float) -> float:
    """The chi-square survival function, Q(ν/2, χ²/2), the regularised upper incomplete gamma (scipy's; round 50 P4.3:
    its own series and continued fraction before)."""
    from scipy import special
    return float(special.gammaincc(ndf / 2.0, chi2 / 2.0)) if chi2 > 0 else 1.0


def null_p(name: str, value: float, row: dict) -> float:
    """The probability that a true curve gives a value this large, for the metrics with a known null: chi2_ndf (with the
    row's ndf), chi2_sigma (one-sided Gaussian) and tail_excess_sigma (two-sided Gaussian). Others have none."""
    if name == "chi2_ndf":
        ndf = row.get("ndf") or 0
        if not ndf:
            return math.nan
        return chi2_p(value * ndf, ndf)
    if name == "chi2_sigma":
        return 0.5 * math.erfc(value / math.sqrt(2))
    if name == "tail_excess_sigma":
        return math.erfc(abs(value) / math.sqrt(2))
    raise HeimdallError(f"'{name}' has no null distribution, so no surprisal or Fisher p-value",
                        hint=f"{', '.join(NULLS)} have one; use cost = \"thresholds\" for the rest")


def cauchy(ps: list[float], weights: list[float]) -> float:
    """The Cauchy combination (Liu and Xie 2020): T = Σ wᵢ tan((½ − pᵢ)π), Σ wᵢ = 1, its p ½ − arctan(T)/π. Valid
    whatever the correlation between the p-values: k copies of one p combine to that p. A p under 1e-15 enters as
    1/(pπ), and a T over 1e15 leaves as 1/(Tπ), where the tangent and the arctangent lose their digits."""
    total = sum(weights)
    if not ps or total <= 0:
        return math.nan
    t = sum(w / total * (1.0 / (p * math.pi) if p < 1e-15 else math.tan((0.5 - p) * math.pi)) for p, w in zip(ps, weights))
    return 1.0 / (t * math.pi) if t > 1e15 else 0.5 - math.atan(t) / math.pi


def tippett(ps: list[float]) -> float:
    """Tippett's least p, Šidák-corrected for the K tests: 1 − (1 − p_min)^K."""
    if not ps:
        return math.nan
    least = min(ps)
    return -math.expm1(len(ps) * math.log1p(-least)) if least < 1.0 else 1.0


P_NOTES = {
    "cct": "cct: the Cauchy combination of each page's p-values under the null of each metric named, weighted by the page's "
           "weight times the metric's; valid under any correlation, so two pages that say the same count once, not twice; "
           "loss −ln p, a p under 1e-300 capped",
    "tippett": "tippett: the least p-value over each page and metric named, Šidák-corrected for their number, "
               "1 − (1 − p_min)^K; one bad page alone flags its point, whatever the rest; loss −ln p, a p under 1e-300 capped",
}


def aggregated(result: Ranking, obs: list[Obs], groups: dict) -> None:
    st = result.settings
    if st.aggregate in P_NOTES:                           # round 50 P4.3, V594: over the metrics with a null alone
        result.notes.append(P_NOTES[st.aggregate])
        names = [n for n in st.metrics if n in NULLS]
        for p in result.points:
            ps, weights = [], []
            for o in groups[(p.stratum, p.point)]:
                for name in names:
                    v = o.row.get(name, math.nan)
                    pv = null_p(name, v, o.row) if not math.isnan(v) else math.nan
                    if not math.isnan(pv):
                        ps.append(min(max(pv, P_FLOOR), 1.0))
                        weights.append(o.weight * st.metrics[name])
            combined = cauchy(ps, weights) if st.aggregate == "cct" else tippett(ps)
            p.loss = -math.log(max(combined, P_FLOOR)) if ps else math.nan
        return
    if st.aggregate == "fisher":
        result.notes.append("fisher: Σ −2 ln p over each page's χ² and tail p-values; needs chi2_ndf (with ndf) and optionally tail_excess_sigma; "
                            "a p-value under 1e-300 is capped, so hopeless fits tie")
        for p in result.points:
            terms, weights = [], []
            for o in groups[(p.stratum, p.point)]:
                x = 0.0
                for name in ("chi2_ndf", "tail_excess_sigma"):
                    if name in st.metrics or name == "chi2_ndf":
                        v = o.row.get(name, math.nan)
                        if not math.isnan(v):
                            pv = null_p(name, v, o.row)
                            if not math.isnan(pv):
                                x += -2 * math.log(max(pv, P_FLOOR))
                terms.append(x)
                weights.append(o.weight)
            p.loss = float(np.average(terms, weights=weights)) if terms else math.nan
        return
    if st.aggregate == "topsis":
        result.notes.append("topsis: 1 − closeness to the best and worst page loss among the stratum's points; pool-dependent: adding "
                            "a curve changes the others' losses (rank reversal)")
        pages: dict = {}
        for o in obs:
            pages.setdefault((o.stratum, o.page), []).append(o)
        best = {k: min((o.loss for o in v if not math.isnan(o.loss)), default=math.nan) for k, v in pages.items()}
        worst = {k: max((o.loss for o in v if not math.isnan(o.loss)), default=math.nan) for k, v in pages.items()}
        for p in result.points:
            dp = dm = 0.0
            for o in groups[(p.stratum, p.point)]:
                k = (o.stratum, o.page)
                span = worst[k] - best[k]
                if math.isnan(o.loss) or not span > 0:
                    continue
                dp += (o.weight * (o.loss - best[k]) / span) ** 2
                dm += (o.weight * (worst[k] - o.loss) / span) ** 2
            p.loss = 1 - math.sqrt(dm) / (math.sqrt(dp) + math.sqrt(dm)) if dp + dm > 0 else 0.0
        return
    result.notes.append("promethee: net outranking flow Φ over the curves of each page, per metric with indifference 0.1 and strict "
                        "preference 1.0 of the good-to-bad span; loss (1 − Φ)/2; pool-dependent, and a 100× blow-up costs no more than a 5×")
    names = list(st.metrics)
    pages = {}
    for o in obs:
        pages.setdefault((o.stratum, o.page), []).append(o)
    flows: dict = {}
    total_w = sum(result.weights[n] for n in names) or 1.0
    for key, group in pages.items():
        for a in group:
            phi = 0.0
            for b in group:
                if a is b:
                    continue
                for n in names:
                    g, bd = st.thresholds_of(n) or (0.0, 1.0)
                    span = abs(bd - g) or 1.0
                    ca, cb = a.cost[n], b.cost[n]
                    if math.isnan(ca) or math.isnan(cb):
                        continue
                    psi = lambda d: min(1.0, max(0.0, (d - 0.1) / 0.9))      # in spans of the hinged cost
                    phi += result.weights[n] / total_w * (psi(cb - ca) - psi(ca - cb))
            flows[id(a)] = phi / max(len(group) - 1, 1)
    for p in result.points:
        vals = [(1 - flows[id(o)]) / 2 for o in groups[(p.stratum, p.point)] if id(o) in flows]
        w = [o.weight for o in groups[(p.stratum, p.point)] if id(o) in flows]
        p.loss = float(np.average(vals, weights=w)) if vals else math.nan
