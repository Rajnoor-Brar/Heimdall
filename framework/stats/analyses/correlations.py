"""`correlations` (round 44 P1.3, S-16): Spearman's ρ, each pair with its n (pairwise-complete): metric × metric over
(point, observable), observable × observable over points (their losses), quantity × metric over points (a number-valued
quantity's values against each metric's median and the loss; a word-valued one left out, said). Each square matrix has
its average-linkage tree on 1 − |ρ| (rankstats), its leaves in the tree's order."""

from __future__ import annotations

import itertools
import math

from .. import metrics
from . import rankstats
from .common import quantities, scored

PAIR = ("a", "b", "rho", "n")
TREE = ("parent", "child", "height", "leaf", "order")


def matrix(columns: dict) -> tuple[list[dict], dict]:
    """Each pair of `columns` ({name: values}) with ρ and n, both ways and the diagonal; and {(a, b): ρ}."""
    rows, rho = [], {}
    names = list(columns)
    for a, b in itertools.product(names, names):
        if (b, a) in rho:
            r, n = rho[(b, a)], next(x["n"] for x in rows if x["a"] == b and x["b"] == a)
        else:
            r, n = rankstats.spearman(columns[a], columns[b])
        rho[(a, b)] = r
        rows.append({"a": a, "b": b, "rho": r, "n": n})
    return rows, rho


def tree(names: list[str], rho: dict) -> list[dict]:
    """The average-linkage tree of `names` on 1 − |ρ|: a row a merge's child, a leaf named, `order` a leaf's place."""
    d = [[1 - abs(rho[(a, b)]) if rho[(a, b)] == rho[(a, b)] else math.nan for b in names] for a in names]
    merges, order = rankstats.average_linkage(d)
    place = {leaf: k for k, leaf in enumerate(order)}
    return [{"parent": p, "child": c, "height": h, "leaf": names[c] if c < len(names) else "",
             "order": place.get(c, "")} for p, c, h in merges]


def _number(tag) -> float | None:
    try:
        return float(tag)
    except (TypeError, ValueError):
        return None


def run(i):
    from . import Result, Table
    names = [n for n in dict.fromkeys(k for r in i.rows for k in r) if n in metrics.REGISTRY]
    by_metric = {n: [float(r.get(n, math.nan)) if isinstance(r.get(n), (int, float)) else math.nan for r in i.rows]
                 for n in names}
    points = scored(i.ranked)
    observables = list(dict.fromkeys(o for p in points for o in p.pages))
    by_observable = {o: [p.pages.get(o, math.nan) for p in points] for o in observables}
    tables, choices = {}, []
    for key, columns in (("metrics", by_metric), ("observables", by_observable)):
        rows, rho = matrix(columns)
        tables[key] = Table(PAIR, rows)
        tables[f"{key}.tree"] = Table(TREE, tree(list(columns), rho))
        constant = [a for a in columns if not any(r == r for (x, y), r in rho.items() if x == a and y != a)]
        if constant and len(columns) > 1:
            choices.append((key, f"no ρ for {', '.join(constant)}: constant, or fewer than 3 shared entries"))
    quantity_rows = []
    words = []
    for q, tags in quantities(i).items():
        if any(_number(t) is None for t in tags):
            words.append(q)
            continue
        x = [_number(i.values.get(p.point, {}).get(q)) for p in points]
        for n in ["loss", *(n for n in names if any(n in p.values for p in points))]:
            y = [p.loss if n == "loss" else p.values.get(n, math.nan) for p in points]
            r, k = rankstats.spearman(x, y)
            quantity_rows.append({"a": q, "b": n, "rho": r, "n": k})
    tables["quantities"] = Table(PAIR, quantity_rows)
    if words:
        choices.append(("quantities", f"left out, its values words: {', '.join(words)}"))
    return Result(tables, tuple(choices))
