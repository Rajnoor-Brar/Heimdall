"""`pareto` (round 44 P1.5, S-16): the points' non-dominated fronts, a board (stratum) apart, by repeated non-dominated
sorting: front 1 is the points no other point dominates, front 2 those only front 1's dominate, and so on.

q dominates p when q is no worse on each of p's costs and better on one; a cost q lacks counts as infinite. Over the
categories' costs (`pareto.csv`): the leaderboard's `dominated` is "not in front 1" (`mark`, called by the ranking when
`[ranking] dominated` asks). Over the groups' losses (`pareto/groups.csv`) when the set has groups: a group's loss is
its observables' losses by `over_objects`, each weighted as ranked. A point with no cost has no front."""

from __future__ import annotations

import math

COLUMNS = ("point", "stratum", "front")


def dominance(costs: list[dict]):
    """d[q, p]: whether q dominates p, over `costs` ({axis: cost} a point)."""
    import numpy as np
    axes = list(dict.fromkeys(k for c in costs for k in c))
    a = np.array([[c.get(k, math.inf) for k in axes] for c in costs], dtype=float).reshape(len(costs), len(axes))
    has = np.array([[k in c for k in axes] for c in costs], dtype=bool).reshape(len(costs), len(axes))
    q, p = a[:, None, :], a[None, :, :]
    no_worse = (~has[None, :, :] | (q <= p)).all(axis=2)
    better = (has[None, :, :] & (q < p)).any(axis=2)
    out = no_worse & better
    out[np.array([not c for c in costs], dtype=bool), :] = False          # a point with no cost dominates none
    return out


def fronts(costs: list[dict]) -> list:
    """Each point's front (1 the non-dominated), None for one with no cost."""
    import numpy as np
    n = len(costs)
    out: list = [None] * n
    if not n:
        return out
    d = dominance(costs)
    left = np.array([bool(c) for c in costs], dtype=bool)
    front = 0
    while left.any():
        front += 1
        beaten = (d & left[:, None]).any(axis=0)
        now = left & ~beaten
        for k in np.flatnonzero(now):
            out[k] = front
        left &= ~now
    return out


def by_board(points: list, costs: list[dict]) -> list:
    """`fronts` a board (stratum) apart, in `points`' order."""
    out: list = [None] * len(points)
    boards: dict = {}
    for k, p in enumerate(points):
        boards.setdefault(p.stratum, []).append(k)
    for ks in boards.values():
        for k, f in zip(ks, fronts([costs[k] for k in ks])):
            out[k] = f
    return out


def mark(result) -> None:
    """The leaderboard's `dominated`: not in the categories' front 1; None for a point with no category."""
    for p, f in zip(result.points, by_board(result.points, [p.categories for p in result.points])):
        p.dominated = None if f is None else f != 1


def group_losses(i, members: list) -> dict:
    """{point: its loss over `members` by `over_objects`, each observable weighted as ranked}."""
    from .. import means
    out = {}
    weights = i.page_weights or {}
    for p in i.ranked.points:
        have = [o for o in members if o in p.pages and p.pages[o] == p.pages[o]]
        if have:
            out[p.point, p.stratum] = means.evaluate(i.settings.over_objects, [p.pages[o] for o in have],
                                                  [weights.get(o, 1.0) for o in have])
    return out


def run(i):
    from . import Result, Table
    points = i.ranked.points
    axes = list(dict.fromkeys(k for p in points for k in p.categories))
    rows = [{"point": p.point, "stratum": p.stratum, "front": f, **p.categories}
            for p, f in zip(points, by_board(points, [p.categories for p in points]))]
    tables = {"": Table((*COLUMNS, *axes), rows)}
    choices = []
    if i.groups:
        losses = {g: group_losses(i, members) for g, members in i.groups.items()}
        costs = [{g: losses[g][p.point, p.stratum] for g in i.groups if (p.point, p.stratum) in losses[g]} for p in points]
        tables["groups"] = Table((*COLUMNS, *i.groups), [{"point": p.point, "stratum": p.stratum, "front": f, **c}
                                                         for p, f, c in zip(points, by_board(points, costs), costs)])
        choices.append(("groups", f"fronts over the groups' losses too ({', '.join(i.groups)}), each by over_objects = "
                                  f"{i.settings.over_objects}"))
    return Result(tables, tuple(choices))
