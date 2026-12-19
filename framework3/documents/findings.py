"""framework/documents/findings.py — the summary's findings and reading key as its templates' fields (round 43 P5.2, R43
§ Prose, D5, D14): computed from the ranking's own numbers (stats.ranking.Ranking), never restated; each number its
template links to the method record's line that made it (prose.method, `stage`).

* `overview(ranked, labels)`: the leader, its loss, the next point and the ratio of theirs, how many are ranked and
  vetoed; with strata ranked apart, each stratum's leader.
* `marginals(ranked, labels)`: the varied quantity whose values' effects spread the most, its best and worst value and
  their effects against their peer groups (× vs peers: e^E).
* `strata(ranked, labels)`: the leader's worst observable and its loss there, and how many points share it as theirs.
* `fields(ranked, labels, key)`: the summary's fields by section, a section left out when its finding has nothing to
  say (its prose blocks are then left out).

`labels`: {point: its name as shown}; `key`: the reading key's lines (the legend, the cost, the gates, the order).
"""

from __future__ import annotations

import math

#: The method record's stages a point's loss is made by, the last first: the one a loss links to is the first recorded.
LOSS_STAGES = ("order", "pages", "page_loss", "cost")


def _stage(ranked, stages=LOSS_STAGES) -> str:
    return next((s for s in stages if getattr(ranked.method, s, ())), stages[-1])


def overview(ranked, labels: dict) -> dict | None:
    ranked_points = [p for p in ranked.points if p.rank]
    if not ranked_points:
        return None
    leaders = [p for p in ranked_points if p.rank == 1]
    leader = leaders[0]
    second = next((p for p in ranked_points if p.stratum == leader.stratum and p.rank == 2), None)
    ratio = second.loss / leader.loss if second and leader.loss > 0 and math.isfinite(second.loss) else None
    return {"leader": labels.get(leader.point, leader.point), "leader_loss": leader.loss,
            "second": labels.get(second.point, second.point) if second else "", "second_loss": second.loss if second else None,
            "ratio": ratio, "ranked": len(ranked_points), "vetoed": sum(1 for p in ranked.points if p.vetoed),
            "strata": [(p.stratum, labels.get(p.point, p.point), p.loss) for p in leaders] if len(leaders) > 1 else [],
            "loss_stage": _stage(ranked)}


def marginals(ranked, labels: dict) -> dict | None:
    best = None
    for marginal in ranked.marginals:
        rows = [r for r in marginal.rows if math.isfinite(r.effect)]
        if len(rows) < 2:
            continue
        low, high = min(rows, key=lambda r: r.effect), max(rows, key=lambda r: r.effect)
        spread = high.effect - low.effect
        if best is None or spread > best[0]:
            best = (spread, marginal.quantity, low, high)
    if best is None:
        return None
    _, quantity, low, high = best
    return {"quantity": quantity, "quantities": len(ranked.marginals), "best": low.value, "best_x": math.exp(low.effect),
            "worst": high.value, "worst_x": math.exp(high.effect), "marginal_stage": _stage(ranked, ("marginals", "order"))}


def strata(ranked, labels: dict) -> dict | None:
    leader = next((p for p in ranked.points if p.rank == 1), None)
    if leader is None or not leader.worst_page or not math.isfinite(leader.worst_loss):
        return None
    ranked_points = [p for p in ranked.points if p.rank]
    return {"leader": labels.get(leader.point, leader.point), "page": leader.worst_page, "loss": leader.worst_loss,
            "shared": sum(1 for p in ranked_points if p.worst_page == leader.worst_page), "ranked": len(ranked_points),
            "failed": leader.failed_pages, "page_stage": _stage(ranked, ("page_loss", "cost"))}


def fields(ranked, labels: dict, key: list[str]) -> dict[str, dict]:
    out = {}
    if (said := overview(ranked, labels)) is not None:
        out["overview"] = {**said, "key": list(key)}
    if (said := marginals(ranked, labels)) is not None:
        out["marginals"] = said
    if (said := strata(ranked, labels)) is not None:
        out["strata"] = said
    return out
