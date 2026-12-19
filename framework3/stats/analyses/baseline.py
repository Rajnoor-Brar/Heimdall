"""Each point against a baseline point or filter: its loss over the baseline's. (Moved from stats/ranking.py, round 42 P4.4.)"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING


from core.primitives.errors import HeimdallError


if TYPE_CHECKING:
    from ..ranking import Ranking


@dataclass
class BaselineRow:
    stratum: str
    point: str
    partner: str                                    # the baseline point it is taken against
    loss: float
    base: float
    delta: float                                    # loss − base: negative is better
    objects: dict = field(default_factory=dict)     # object → the page loss less the partner's
    is_baseline: bool = False


@dataclass
class Baseline:
    filter: dict
    rows: list = field(default_factory=list)
    unmatched: list = field(default_factory=list)   # (stratum, point, why): never dropped quietly


def baseline_filter(given, values: dict) -> dict:
    """`[ranking].baseline` as a filter {quantity: value}: a table as it is, a point's name as that point's every quantity."""
    if isinstance(given, str):
        if given not in values:
            raise HeimdallError(f"[ranking].baseline: no point '{given}'", hint="a point's name, or a filter { quantity = \"value\" }")
        return dict(values[given])
    return {str(k): str(v) for k, v in dict(given).items()}


def baseline(result: Ranking, values: dict, given=None) -> Baseline:
    """Each point's Δ against the baseline point equal to it on every quantity the filter leaves alone (the filter's values on the
    others): its Δloss, and its Δloss on each object. A point with no partner, or none of whose values are known, is listed as
    unmatched with the reason."""
    given = result.settings.baseline if given is None else given
    if not given:
        raise HeimdallError("no baseline: [ranking].baseline is not set")
    wanted = baseline_filter(given, values)
    known = set().union(*(set(a) for a in values.values())) if values else set()
    for quantity in wanted:
        if quantity not in known:
            raise HeimdallError(f"[ranking].baseline: '{quantity}' is not a quantity of these points", hint="quantities: " + ", ".join(sorted(known)))
    by_values: dict = {}
    for ps in result.points:
        if ps.point in values:
            by_values.setdefault(frozenset((k, str(v)) for k, v in values[ps.point].items()), []).append(ps)
    out = Baseline(wanted)
    for ps in result.points:
        if ps.point not in values:
            out.unmatched.append((ps.stratum, ps.point, "not a point of the sweep (a merged curve), or its values were not recorded"))
            continue
        mine = {k: str(v) for k, v in values[ps.point].items()}
        partners = by_values.get(frozenset({**mine, **wanted}.items()), [])
        partner = next((q for q in partners if q.stratum == ps.stratum), partners[0] if partners else None)
        if partner is None:
            out.unmatched.append((ps.stratum, ps.point, "no point equal to it but for " + ", ".join(f"{k} = {v}" for k, v in wanted.items())))
            continue
        if ps.loss != ps.loss or partner.loss != partner.loss:
            out.unmatched.append((ps.stratum, ps.point, f"it or its baseline {partner.point} has no loss"))
            continue
        objects = {}
        for page, loss in ps.pages.items():
            name = page.rsplit("/", 1)[-1]
            other = next((v for k, v in partner.pages.items() if k.rsplit("/", 1)[-1] == name), None)
            if other is not None:
                objects[name] = loss - other
        out.rows.append(BaselineRow(ps.stratum, ps.point, partner.point, ps.loss, partner.loss, ps.loss - partner.loss, objects,
                                    partner is ps or all(mine.get(k) == v for k, v in wanted.items())))
    return out
