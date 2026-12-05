"""`slices` (round 42 P5.2, S-15; X4): per observable, each (quantity, value) slice: its points' mean metric values, mean
costs and mean loss there (weighted by their priors), the costs by the chain's own steps on the set's rows. `worst`: the
WORST observables where the leader's loss is worst, read by round 44's `duet_slices`."""

from __future__ import annotations

from ..chain import costs, observations
from .common import prior, quantities, scored, weighted_mean

#: How many observables `slices/worst.csv` holds (X4).
WORST = 10


def run(i):
    from . import Result, Table
    st = i.settings
    names = list(st.metrics)
    kept = {p.point for p in scored(i.ranked)}
    obs = [o for o in observations(i.rows, st) if o.point in kept]
    costs(obs, st)
    by_page: dict = {}
    for o in obs:
        by_page.setdefault(o.page, []).append(o)
    every = quantities(i)
    columns = ("quantity", "value", "points", "loss", *names, *(f"{n} cost" for n in names))
    tables = {}
    for page, group in by_page.items():
        rows = []
        for q, tags in every.items():
            for tag in tags:
                mine = [o for o in group if str(i.values.get(o.point, {}).get(q)) == tag]
                w = [prior(i, o.point) for o in mine]
                rows.append({"quantity": q, "value": tag, "points": len(mine),
                             "loss": weighted_mean(zip((o.loss for o in mine), w)),
                             **{n: weighted_mean(zip((float(o.row.get(n, float("nan"))) for o in mine), w)) for n in names},
                             **{f"{n} cost": weighted_mean(zip((o.cost[n] for o in mine), w)) for n in names}})
        tables[page] = Table(columns, rows)
    leader = next((p for p in i.ranked.points if p.rank == 1 and p.point in kept), None)
    worst = sorted(((loss, o) for o, loss in (leader.pages.items() if leader else ()) if loss == loss), reverse=True)
    tables["worst"] = Table(("observable", "point", "loss"),
                            [{"observable": o, "point": leader.point, "loss": loss} for loss, o in worst[:WORST]])
    return Result(tables)
