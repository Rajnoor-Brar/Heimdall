"""The explorer's data (round 57 P5, R42 A14, D4): what a page needs to weigh a stat set's categories and observables
again without the chain's first steps.

- `costs.csv`: a row a (point, observable, category) with a cost: the chain's `Obs.categories` (C[p,o,k], after
  `over_metrics`), in the chain's own order, each cost written to the last bit (`repr`), so the losses made from it
  are the chain's to 1e-12.
- `explorer.json`: the chain's last two means (`over_categories`, `over_objects`), each category's weight, each
  observable's weight as the chain used it (its figure's or the set's, groups split, × `objects_by`'s factor) and how
  many ways its groups split it (`split`: the set's own weight is the chain's × it), the set's groups, each point's
  veto and why, the recorded order and ranks, and whether a page can follow the chain (U3: `aggregate = "rms"`, no
  `debias`, one leaderboard, both means among `FOLLOWED`; and `objects_by = "equal"`, since a decorrelated factor is
  found again from the new losses), with why not.

`reweighed` is the page's arithmetic in Python: the reference the explorer's JS is held to (tests/js).
"""

from __future__ import annotations

import csv
import io
import json
import math
from pathlib import Path

from . import chain, means, metrics

COSTS = "costs.csv"
EXPLORER = "explorer.json"
COLUMNS = ("point", "stratum", "observable", "category", "cost")
#: The means the explorer's JS holds (D5): the power means of `means.py`.
FOLLOWED = ("linear", "rms", "cubic", "geometric", "harmonic", "min", "max", "power")


def cost_rows(obs: list) -> list[dict]:
    """Each observation's category costs, a row each, in the chain's order (its observations, its categories)."""
    return [{"point": o.point, "stratum": o.stratum, "observable": o.page, "category": k, "cost": c}
            for o in obs for k, c in o.categories.items()]


def unfollowed(st, flat: bool) -> list[str]:
    """Why a page cannot weigh this chain again (U3): empty when it can."""
    why = []
    if st.aggregate != "rms":
        why.append(f'[ranking].aggregate is "{st.aggregate}": a point\'s loss is not its observables\' mean')
    if st.debias:
        why.append("[ranking].debias is on")
    if not flat:
        why.append("its strata are ranked apart, a leaderboard each")
    if st.objects_by != "equal":
        why.append(f'[ranking].objects_by is "{st.objects_by}": each observable\'s factor is found again from the new losses')
    for key in ("over_categories", "over_objects"):
        name = getattr(st, key)
        if name not in FOLLOWED:
            why.append(f'[ranking].{key} is "{name}", a mean the page does not hold ({", ".join(FOLLOWED)} it does)')
    return why


def _number(value: float):
    return None if value != value else float(value)


def data_of(ranked, groups: dict | None = None) -> dict:
    """explorer.json's content for a ranked set (`ranked.observations` the chain's, as rank left them)."""
    st, obs = ranked.settings, ranked.observations
    present = [k for k in metrics.CATEGORIES if any(k in o.categories for o in obs)]
    why = unfollowed(st, ranked.flat)
    return {
        "over_categories": st.over_categories, "over_objects": st.over_objects,
        "category_weights": {k: float(st.category_weights.get(k, 1.0)) for k in present},
        "weights": {o.page: float(o.weight) for o in obs},
        "split": {o: n for o in dict.fromkeys(o.page for o in obs)
                  if (n := math.prod(len(m) for m in (groups or {}).values() if o in m)) != 1},
        "objects_by": st.objects_by,
        "groups": {g: list(members) for g, members in (groups or {}).items()},
        "points": [{"point": p.point, "stratum": p.stratum, "loss": _number(p.loss), "rank": p.rank,
                    "vetoed": p.vetoed, "failed_pages": p.failed_pages, "gate_reason": p.gate_reason}
                   for p in ranked.points],
        "follows": not why, "why": why,
    }


def write(numbers: Path, ranked, groups: dict | None = None) -> None:
    """costs.csv and explorer.json under `numbers` (statistics/<set>/), each written whole."""
    from core.primitives import fileio
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in cost_rows(ranked.observations):
        writer.writerow([row[c] if c != "cost" else repr(float(row[c])) for c in COLUMNS])
    fileio.write_atomic(numbers / COSTS, out.getvalue())
    fileio.write_atomic(numbers / EXPLORER, json.dumps(data_of(ranked, groups), indent=1) + "\n")


def read_costs(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return [{**row, "cost": float(row["cost"])} for row in csv.DictReader(handle)]


def reweighed(rows: list[dict], data: dict, category_weights: dict | None = None, weights: dict | None = None) -> dict:
    """{(stratum, point): loss}: `over_objects` of `over_categories` over the cost rows (costs.csv's, in its order), each
    category weighted by `category_weights` (explorer.json's when None), each observable by `weights` (likewise). A
    point with no observable left has a NaN loss."""
    category_weights = data["category_weights"] if category_weights is None else category_weights
    weights = data["weights"] if weights is None else weights
    observed: dict = {}
    for row in rows:
        observed.setdefault((row["stratum"], row["point"], row["observable"]), {})[row["category"]] = row["cost"]
    by_point: dict = {}
    for (stratum, point, observable), categories in observed.items():
        loss = chain.over_categories(categories, data["over_categories"], category_weights)
        if loss == loss:
            by_point.setdefault((stratum, point), []).append((loss, float(weights.get(observable, 1.0))))
    return {key: means.evaluate(data["over_objects"], [v for v, _ in pairs], [w for _, w in pairs]) if pairs else math.nan
            for key, pairs in by_point.items()}
