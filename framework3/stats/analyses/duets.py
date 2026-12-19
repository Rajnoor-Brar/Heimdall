"""`duets` (round 42 P5.2, S-15; K2, K3, Q3, Q3b, V553): each pair of varied quantities (q, r). A cell (a, b) is the stratum
q = a, r = b: its points' mean loss (weighted by their priors), its mean in ln(δ + L) (`log_mean`), best and worst; each
axis's sections (a value's best, mean and worst over all its points). The matrix: a panel per stratum of the rest R (the
other varied quantities), each the pair's grid of its points' losses; the duet is the panels' cell-wise mean. The panels
are laid out by `split`. `<q>-<r>.observables`: the matrix again over one observable's loss, for each of the `WORST`
observables where the leader's loss is worst (slices' `worst`), read by `duet_slices`."""

from __future__ import annotations

import itertools
import math

from .common import log_mean, prior, quantities, scored, spread, weighted_mean

#: An axis of panels reads well at 8 to 12 entries (Q3).
NEAR = (8, 12)


def _far(n: int) -> int:
    """How far an axis of n entries is from NEAR: 0 inside it."""
    return max(NEAR[0] - n, 0, n - NEAR[1])


def split(rest: dict[str, int]) -> tuple[tuple, tuple, tuple]:
    """R's quantities ({quantity: its number of values}) laid on two axes of panels (Q3): (rows, columns, averaged).
    One quantity: a row of panels. Two: a grid. Three or more: every split into two non-empty axes, each axis the product
    of its quantities' values, the one nearest to 8–12 entries on both (ties: the more even, then the order given). A
    quantity is averaged only when no split keeps both axes at 12 or fewer: the one with the fewest values, again until
    one does (Q3b)."""
    names = list(rest)
    if len(names) <= 1:
        return (), tuple(names), ()
    if len(names) == 2:
        return (names[0],), (names[1],), ()
    best = None
    for k in range(1, len(names)):
        for rows in itertools.combinations(names, k):
            cols = tuple(n for n in names if n not in rows)
            a, b = math.prod(rest[n] for n in rows), math.prod(rest[n] for n in cols)
            key = (_far(a) + _far(b), abs(a - b))
            if max(a, b) <= NEAR[1] and (best is None or key < best[0]):
                best = (key, rows, cols)
    if best is not None:
        return best[1], best[2], ()
    fewest = min(names, key=lambda n: (rest[n], names.index(n)))
    rows, cols, averaged = split({n: v for n, v in rest.items() if n != fewest})
    return rows, cols, (fewest, *averaged)


CELL_COLUMNS = ("axis", "q", "r", "mean", "log_mean", "best", "worst", "best_point", "points")


def run(i):
    from . import Result, Table
    points = scored(i.ranked)
    every = quantities(i)
    tables, choices = {}, []
    tag = lambda p, q: str(i.values.get(p.point, {}).get(q))      # noqa: E731
    for q, r in itertools.combinations(every, 2):
        rows = []
        for a in every[q]:
            for b in every[r]:
                mine = [p for p in points if tag(p, q) == a and tag(p, r) == b]
                rows.append(_cell("", a, b, mine, i))
        for axis in (q, r):
            for value in every[axis]:
                mine = [p for p in points if tag(p, axis) == value]
                rows.append(_cell(axis, value if axis == q else "", value if axis == r else "", mine, i))
        tables[f"{q}-{r}"] = Table(CELL_COLUMNS, rows)
        rest = {n: len(v) for n, v in every.items() if n not in (q, r)}
        prow, pcol, averaged = split(rest)
        tables[f"{q}-{r}.matrix"] = Table(("panel_row", "panel_column", *(f"row {n}" for n in prow),
                                           *(f"column {n}" for n in pcol), q, r, "loss", "points", "best_point"),
                                          _matrix(points, every, q, r, prow, pcol, tag))
        worst = _worst(i)
        if worst:
            tables[f"{q}-{r}.observables"] = Table(
                ("observable", *tables[f"{q}-{r}.matrix"].columns),
                [{"observable": o, **row} for o in worst
                 for row in _matrix(points, every, q, r, prow, pcol, tag, lambda p, o=o: p.pages.get(o))])
        if averaged:
            choices.append((f"{q}-{r}", f"averaged over {', '.join(averaged)}: no split of the rest keeps both axes "
                                        f"at {NEAR[1]} panels or fewer (Q3b)"))
    return Result(tables, tuple(choices))


def _cell(axis: str, a: str, b: str, mine: list, i) -> dict:
    best, _, worst = spread([p.loss for p in mine])
    return {"axis": axis, "q": a, "r": b, "mean": weighted_mean((p.loss, prior(i, p.point)) for p in mine),
            "log_mean": log_mean((p.loss, prior(i, p.point)) for p in mine),
            "best": best, "worst": worst, "best_point": min(mine, key=lambda p: p.loss).point if mine else "",
            "points": len(mine)}


def _worst(i) -> list[str]:
    """The observables where the leader's loss is worst, `WORST` of them (slices' rule)."""
    from .slices import WORST
    leader = next((p for p in scored(i.ranked) if p.rank == 1), None)
    worst = sorted(((loss, o) for o, loss in (leader.pages.items() if leader else ()) if loss == loss), reverse=True)
    return [o for _, o in worst[:WORST]]


def _matrix(points: list, every: dict, q: str, r: str, prow: tuple, pcol: tuple, tag, loss_of=None) -> list[dict]:
    """A row per (panel, cell): the panel's place, its tiers' values, the cell, the mean loss of its points (one, unless
    a quantity is averaged; `loss_of(point)` when given, an observable's), how many, and the least's point (its marks
on the cell)."""
    given, loss_of = loss_of is not None, loss_of or (lambda p: p.loss)
    out = []
    row_keys = list(itertools.product(*(every[n] for n in prow)))
    col_keys = list(itertools.product(*(every[n] for n in pcol)))
    for (ri, rk), (ci, ck) in itertools.product(enumerate(row_keys), enumerate(col_keys)):
        fixed = dict(zip(prow, rk)) | dict(zip(pcol, ck))
        panel = [p for p in points if all(tag(p, n) == v for n, v in fixed.items())]
        for a in every[q]:
            for b in every[r]:
                here = [(loss_of(p), p.point) for p in panel if tag(p, q) == a and tag(p, r) == b]
                if given:                                    # an observable a point lacks: not in its mean
                    here = [(x, n) for x, n in here if x is not None and x == x]
                mine = [x for x, _ in here]
                out.append({"panel_row": ri, "panel_column": ci, **{f"row {n}": v for n, v in zip(prow, rk)},
                            **{f"column {n}": v for n, v in zip(pcol, ck)}, q: a, r: b,
                            "loss": sum(mine) / len(mine) if mine else math.nan, "points": len(mine),
                            "best_point": min(here)[1] if here else ""})
    return out
