"""`robustness` (round 44 P1.4, S-16): how far a point's rank rests on the observables drawn and on the chain's choices.

The bootstrap: B = `[ranking] bootstrap` resamples of the set's observables, drawn with replacement, each ranked again by
the chain as recorded (an observable drawn twice counts twice). Seeded by the set's numbers stamp, its first 16 hex digits
(I5): the same set gives the same bytes. Each point: its median rank over the resamples, its 16 and 84 % ranks (linear
between ranks), and P(rank 1), the share of resamples it leads its board in; `resamples` counts those that rank it.

The alternatives: the recorded order against the order each other chain gives, by Kendall's τ-b over the points both
rank: each of the chain's three means (`over_metrics`, `over_categories`, `over_objects`) set to the arithmetic mean
(`linear`), then to `max`, the rest as recorded; and each weighting the record lists away from 1, set to 1 (A7). Each row
names the points that move most."""

from __future__ import annotations

import dataclasses

from .rankstats import kendall_b

COLUMNS = ("point", "stratum", "rank", "rank_median", "rank_16", "rank_84", "p_best", "resamples")
CHAIN_COLUMNS = ("alternative", "changed", "tau_b", "points", "moved")
STEPS = ("over_metrics", "over_categories", "over_objects")
MEANS = ("linear", "max")
MOVED = 3                                            # the points named per alternative, those that move most


def ranks_of(ranked) -> dict:
    """{(stratum, point): rank} of the points ranked."""
    return {(p.stratum, p.point): p.rank for p in ranked.points if p.rank is not None}


def resampled(rows: list[dict], drawn: list[str], page_weights: dict | None) -> tuple[list[dict], dict | None]:
    """The rows of the observables `drawn`, an observable drawn k times as k observables (`<o>#2`, …), and their weights."""
    by: dict = {}
    for r in rows:
        by.setdefault(r["page"], []).append(r)
    out, seen, weights = [], {}, {}
    for o in drawn:
        seen[o] = seen.get(o, 0) + 1
        name = o if seen[o] == 1 else f"{o}#{seen[o]}"
        out += [r if name == o else {**r, "page": name} for r in by[o]]
        if page_weights and o in page_weights:
            weights[name] = page_weights[o]
    return out, weights or None


def bootstrap(rows: list[dict], settings, page_weights, b: int, seed: int) -> dict:
    """{(stratum, point): [its rank on each resample that ranks it]}."""
    import numpy as np
    from .. import chain
    pages = list(dict.fromkeys(r["page"] for r in rows))
    rng = np.random.default_rng(seed)
    out: dict = {}
    for _ in range(b):
        drawn = [pages[k] for k in rng.integers(0, len(pages), len(pages))]
        picked, weights = resampled(rows, drawn, page_weights)
        for key, rank in ranks_of(chain.rank(picked, settings, weights, None)).items():
            out.setdefault(key, []).append(rank)
    return out


def alternatives(settings, page_weights) -> list[tuple[str, str, object, object]]:
    """(name, what changed, settings, page weights) of each other chain."""
    out = []
    for step in STEPS:
        for mean in MEANS:
            out.append((f"{step} = {mean}", f"{getattr(settings, step)} → {mean}",
                        dataclasses.replace(settings, **{step: mean}), page_weights))
    if settings.weights_by != "equal" or any(w != 1.0 for w in settings.metrics.values()):
        out.append(("metric weights at 1", ", ".join(f"{n} {w:g}" for n, w in settings.metrics.items() if w != 1.0)
                    or f"weights_by = {settings.weights_by}",
                    dataclasses.replace(settings, metrics=dict.fromkeys(settings.metrics, 1.0), weights_by="equal"),
                    page_weights))
    if any(w != 1.0 for w in settings.category_weights.values()):
        out.append(("category weights at 1", ", ".join(f"{c} {w:g}" for c, w in settings.category_weights.items() if w != 1.0),
                    dataclasses.replace(settings, category_weights={}), page_weights))
    given = {**{g: float(w) for g, w in settings.weights.items()}, **(page_weights or {})}
    if any(w != 1.0 for w in given.values()):
        out.append(("observable weights at 1", ", ".join(f"{o} {w:g}" for o, w in given.items() if w != 1.0),
                    dataclasses.replace(settings, weights={}), None))
    if settings.objects_by != "equal":
        out.append(("objects_by = equal", f"{settings.objects_by} → equal",
                    dataclasses.replace(settings, objects_by="equal"), page_weights))
    return out


def against(recorded: dict, other: dict) -> tuple[float, int, str]:
    """τ-b of two rankings over the points both rank, its n, and the points that move most ("<point> 3→7")."""
    shared = [k for k in recorded if k in other]
    tau, n = kendall_b([recorded[k] for k in shared], [other[k] for k in shared])
    moved = sorted((k for k in shared if other[k] != recorded[k]), key=lambda k: (-abs(other[k] - recorded[k]), k))
    return tau, n, "; ".join(f"{k[1]} {recorded[k]}→{other[k]}" for k in moved[:MOVED])


def run(i):
    import numpy as np
    from . import Result, Table
    from .. import chain
    from ..method import Choice
    st, b = i.settings, i.settings.bootstrap
    recorded = ranks_of(i.ranked)
    drawn = bootstrap(i.rows, st, i.page_weights, b, i.seed)
    rows = []
    for p in i.ranked.points:
        got = drawn.get((p.stratum, p.point), [])
        q = np.percentile(got, [50, 16, 84]) if got else (None, None, None)
        rows.append({"point": p.point, "stratum": p.stratum, "rank": p.rank,
                     **dict(zip(("rank_median", "rank_16", "rank_84"), (None if v is None else float(v) for v in q))),
                     "p_best": sum(r == 1 for r in got) / b, "resamples": len(got)})
    chains = []
    for name, changed, settings, weights in alternatives(st, i.page_weights):
        tau, n, moved = against(recorded, ranks_of(chain.rank(i.rows, settings, weights, None)))
        chains.append({"alternative": name, "changed": changed, "tau_b": tau, "points": n, "moved": moved})
    choice = Choice("bootstrap", b, st.source("bootstrap"),
                    f"{b} resamples of the set's observables, drawn with replacement, each ranked again by the chain; "
                    f"seeded by the numbers stamp, {i.seed:016x}")
    return Result({"": Table(COLUMNS, rows), "chains": Table(CHAIN_COLUMNS, chains)}, (choice,))
