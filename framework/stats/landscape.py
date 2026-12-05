"""The tuning landscape (round 34 P7c.1, F1): for each pair of the quantities a set's ranked points vary, each pair of
their values with the lowest loss among the points that share it (profiled over the other quantities; with two
quantities, each point's own loss), and its mean and worst there; the points that ran, the best, the top `best_n`, and
each quantity's best, mean and worst loss per value (its side profile), with the Marginals of both. Every loss is a
ranked point's (a rank and a finite loss; the vetoed are apart). A view of the ranking's own numbers: nothing is
measured again."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path

from .ranking import Ranking, varied


@dataclass(frozen=True)
class Axis:
    """One quantity of a landscape: its values in the order met, where each sits (the number it is, else its place),
    whether those are numbers, and whether it is drawn logarithmic (numbers above 0, spanning more than a factor 100);
    `label`, what a reader sees for the quantity (round 40, V539: its axis title), its name when none is given."""
    quantity: str
    values: tuple
    at: tuple
    numeric: bool
    log: bool
    label: str = ""

    @property
    def shown(self) -> str:
        return self.label or self.quantity

    def of(self, value: str) -> float:
        return self.at[self.values.index(value)]


@dataclass(frozen=True)
class Landscape:
    """A pair's landscape: each pair of values met, (x, y, its lowest loss, whose it is, the mean loss there (arithmetic),
    the highest, how many points); every ranked point at its pair (`ran`), the vetoed ones apart; the best point and the
    top `best_n`, by rank; the quantities profiled over; the Marginals of x and y (None for one the ranking has none
    of); x's and y's side profiles, {value: (best, mean, worst, points)} over the ranked points with that value."""
    x: Axis
    y: Axis
    cells: tuple                     # (x, y, best, point, mean, worst, n): a pair of values over its ranked points
    ran: tuple                       # (x, y, point) every ranked point
    vetoed: tuple                    # (x, y, point) every vetoed point
    best: str
    top: tuple                       # the best `best_n` points, best first
    profiled: tuple
    marginals: tuple                 # (x's Marginal or None, y's)
    sides: tuple = ({}, {})          # x's and y's {value: (best, mean, worst, n)}

    def at(self, point: str) -> tuple[float, float]:
        """Where a point sits."""
        return next((x, y) for x, y, p in self.ran + self.vetoed if p == point)


def axis_of(quantity: str, values: list, numbers: dict | None = None, label: str = "") -> Axis:
    """A quantity's axis: its values (tags) placed at the numbers `numbers` gives them ({tag: value}) where every one
    is a number, else at their places 0, 1, …; `label` its title."""
    try:
        at = tuple(float((numbers or {}).get(v, v)) for v in values)
        numeric = all(math.isfinite(a) for a in at)
    except (TypeError, ValueError):
        numeric = False
    if not numeric:
        at = tuple(float(i) for i in range(len(values)))
    log = numeric and min(at) > 0 and max(at) > 100 * min(at)
    return Axis(quantity, tuple(values), at, numeric, log, label)


def landscapes(ranked: Ranking, values: dict | None = None, numbers: dict | None = None, best_n: int = 5,
               labels: dict | None = None) -> list[Landscape]:
    """Each pair of the varied quantities' landscape, in the order the quantities are met. `values`: {point: {quantity:
    tag}} (the ranking's own when None); `numbers`: {quantity: {tag: value}}, the values' numbers where known; `labels`:
    {quantity: its axis title} (V539). A set varying fewer than two quantities has none."""
    labels = labels or {}
    values = ranked.values if values is None else values
    known = [p for p in ranked.points if p.point in values]
    good = sorted((p for p in known if p.rank is not None and p.loss == p.loss), key=lambda p: (p.rank, p.loss))
    if not good:
        return []
    every = varied(values, {p.point for p in good})
    names = list(every)
    out = []
    for i, xq in enumerate(names):
        for yq in names[i + 1:]:
            x, y = (axis_of(q, every[q], (numbers or {}).get(q), labels.get(q, "")) for q in (xq, yq))

            def place(p, x=x, y=y, xq=xq, yq=yq):
                chosen = values[p.point]
                vx, vy = str(chosen.get(xq)), str(chosen.get(yq))
                return (x.of(vx), y.of(vy)) if vx in x.values and vy in y.values else None
            met: dict = {}                           # a pair of values → its ranked points, best first
            for p in good:
                if (where := place(p)) is not None:
                    met.setdefault(where, []).append(p)
            cells = tuple((w[0], w[1], *_summed(ps)[:1], min(ps, key=lambda q: q.loss).point, *_summed(ps)[1:])
                          for w, ps in met.items())
            ran = tuple((*w, p.point) for p in good if (w := place(p)) is not None)
            vetoed = tuple((*w, p.point) for p in known if p.vetoed and (w := place(p)) is not None)
            by = {m.quantity: m for m in ranked.marginals}
            out.append(Landscape(x, y, cells, ran, vetoed, good[0].point, tuple(p.point for p in good[:max(1, int(best_n))]),
                                 tuple(q for q in names if q not in (xq, yq)), (by.get(xq), by.get(yq)),
                                 (_side(good, values, xq, x), _side(good, values, yq, y))))
    return out


def _summed(points) -> tuple:
    """Points' (lowest, mean, highest loss, how many): the mean arithmetic."""
    losses = [p.loss for p in points]
    return min(losses), math.fsum(losses) / len(losses), max(losses), len(losses)


def _side(good, values, quantity: str, axis: Axis) -> dict:
    """A quantity's side profile: each of its values' (best, mean, worst, n) over the ranked points with it."""
    by: dict = {}
    for p in good:
        tag = str(values[p.point].get(quantity))
        if tag in axis.values:
            by.setdefault(tag, []).append(p)
    return {tag: _summed(by[tag]) for tag in axis.values if tag in by}


# ── its table (round 42 P3.4: moved from plot/figures/landscape.py, numbers, not drawing) ─────────────────────

BLOCKS = (("best L (lowest over the pair's ranked points)", 2), ("mean L (arithmetic, over the pair's ranked points)", 4),
          ("worst L (highest over the pair's ranked points)", 5))     # a csv block's corner, and its cell's index


def write_csv(landscape, path: Path) -> Path:
    """<x>-<y>.csv: the pairs' best, mean and worst loss as three matrices side by side, x's values across the one top
    row (each block's), y's down the one left column, in the order they sit on their axes; each block's corner says
    how its numbers are made; a pair no ranked point has is empty. 10 significant digits."""
    xs = sorted(landscape.x.values, key=landscape.x.of)
    ys = sorted(landscape.y.values, key=landscape.y.of)
    cell = {(c[0], c[1]): c for c in landscape.cells}
    head = []
    for b, (name, _) in enumerate(BLOCKS):
        head += [f"{landscape.y.quantity} \\ {landscape.x.quantity}: {name}" if b == 0 else name, *xs]
    rows = [head]
    for y in ys:
        row = []
        for b, (_, k) in enumerate(BLOCKS):
            row.append(y if b == 0 else "")
            for x in xs:
                c = cell.get((landscape.x.of(x), landscape.y.of(y)))
                row.append("" if c is None else "%.10g" % c[k])
        rows.append(row)
    with path.open("w", encoding="utf-8", newline="") as out:
        csv.writer(out, lineterminator="\n").writerows(rows)
    return path
