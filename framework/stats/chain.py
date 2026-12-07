"""The ranking's chain (design 20 § The chain; round 42 S-10, V551): a stat set's values through four steps, each a mean
of `means.REGISTRY` with its weights.

    v[p,o,m] --cost--> c[p,o,m] --over_metrics--> C[p,o,k] --over_categories--> L[p,o] --over_objects--> L[p]

- `cost` (`[ranking] cost`, "thresholds"): a metric's value as a cost, an observable's points the pool where a cost is
  pool-dependent (median, mad, minmax), as a page's curves were.
- `over_metrics` ("rms"): within a category, each metric weighted by `[ranking] metrics` (times CRITIC's with
  `weights_by = "critic"`).
- `over_categories` ("rms"): each category weighted by `category_weights` (1).
- `over_objects` ("rms"; `over_pages` is read as it, said once): each observable weighted by the set's `objects` and its
  groups (a group's weight split among its members, A6: no over-groups step), else `[ranking] weights` globs; divided,
  with `objects_by = "decorrelated"`, by its summed |ρ| (Spearman, over points) with the others. Manual × automatic.

The defaults reproduce the ranking before round 42 to the last bit: where a step is "rms" with unit weights it is computed
in that ranking's own order of operations (a vectorised sum rounds differently), any other mean by `means.evaluate`.
Priors (`priors`) and stratum weights (`stratum_weights`) weigh points where points are averaged, the marginals, never a
point's own loss; debiased values (`debias`) are shown beside the values, never in a cost (ranking.py).
"""

from __future__ import annotations

import fnmatch
import math
from dataclasses import dataclass, field

import numpy as np

from runner.errors import HeimdallError

from . import means, metrics
from .aggregate import null_p
from .settings import CRITIC_MIN, P_FLOOR, Settings


# ── observations and their costs ─────────────────────────────────────────────────────────────

@dataclass
class Obs:
    cell: str
    page: str
    object: str
    point: str
    row: dict
    weight: float = 1.0
    cost: dict = field(default_factory=dict)        # metric → cost (NaN where the metric is missing)
    categories: dict = field(default_factory=dict)    # category → its RMS of costs
    loss: float = math.nan


def weight_of(object_path: str, page: str, st: Settings, page_weights: dict | None) -> tuple[float, str, str]:
    """A page's weight, where it came from and what it beat: its figure's `weight`, else the first glob of
    `[ranking].weights` that matches the object's short name, its path or the page, else 1. A glob keyed by a page of
    a plot set (`<batch>/d01*`) that matches none is read as keyed by the observable, its last part (X6, `bridged`)."""
    short = object_path.rsplit("/", 1)[-1]
    glob = next((g for g in st.weights if fnmatch.fnmatch(short, g) or fnmatch.fnmatch(object_path, g) or fnmatch.fnmatch(page, g)), None)
    read = ""
    if glob is None:
        glob = next((g for g in st.weights if (tail := bridged(g)) and fnmatch.fnmatch(short, tail)), None)
        read = f", keyed by page, read as keyed by observable ('{bridged(glob)}')" if glob is not None else ""
    if page_weights and page in page_weights:
        beat = f"over [ranking].weights' '{glob}' = {float(st.weights[glob]):g}" if glob is not None else ""
        return float(page_weights[page]), "figure", beat
    if glob is not None:
        return float(st.weights[glob]), st.source("weights"), f"the glob '{glob}'{read}"
    return 1.0, "default", ""


def bridged(glob: str) -> str:
    """A `[ranking] weights` glob keyed by a plot set's page (`<batch>/<object>`) read as keyed by its observable: its last
    part (X6); "" for a glob with no `/`."""
    return glob.rsplit("/", 1)[1] if "/" in glob else ""


def page_weight(object_path: str, page: str, st: Settings, page_weights: dict | None) -> float:
    """A page's weight: see weight_of."""
    return weight_of(object_path, page, st, page_weights)[0]


def observations(rows: list[dict], st: Settings, page_weights: dict | None = None) -> list[Obs]:
    """The curves with a loss: a page's reference curve has none; when any page is measured against data, only those pages count
    (a page against its first curve ranks the curves against a generator, not the data)."""
    by_page: dict = {}
    for row in rows:
        by_page.setdefault((row["cell"], row["page"]), []).append(row)
    against_curve = {key for key, group in by_page.items() if any(r.get("is_reference") for r in group)}
    keep = [k for k in by_page if k not in against_curve] or list(by_page)
    out = []
    for key in keep:
        for row in by_page[key]:
            if not row.get("is_reference"):
                out.append(Obs(row["cell"], row["page"], row.get("object", ""), row["point"], row,
                               page_weight(row.get("object", ""), row["page"], st, page_weights)))
    return out


def _cost_column(name: str, obs: list[Obs], st: Settings) -> list[float]:
    """The cost of one metric for the observations of one page."""
    m = metrics.REGISTRY[name]
    values = [o.row.get(name, math.nan) for o in obs]
    if st.cost == "thresholds":
        if st.thresholds_of(name) is None:
            raise HeimdallError(f"'{name}' has no thresholds, so it cannot be hinged", hint=f"[ranking.thresholds] {name} = [good, bad], or another cost")
        return [m.cost(v, st.thresholds.get(name)) if not math.isnan(v) else math.nan for v in values]
    if st.cost == "surprisal":
        return [(-math.log(max(null_p(name, v, o.row), P_FLOOR)) if not math.isnan(v) else math.nan) for v, o in zip(values, obs)]
    if m.polarity in ("higher", "descriptor"):
        raise HeimdallError(f"'{name}' cannot be normalised against the pool ({st.cost})", hint='use cost = "thresholds"')
    q = np.array([m.oriented(v) if not math.isnan(v) else math.nan for v in values], dtype=float)
    ok = np.isfinite(q)
    if not ok.any():
        return [math.nan] * len(q)
    good, bad = st.thresholds_of(name) or (0.0, 1.0)
    if st.cost == "median":
        floor = max(abs(good), 1e-12)
        return list(np.where(ok, q / max(float(np.median(q[ok])), floor), np.nan))
    if st.cost == "mad":
        med = float(np.median(q[ok]))
        mad = 1.4826 * float(np.median(np.abs(q[ok] - med)))
        z = (q - med) / max(mad, 0.1 * abs(bad - good), 1e-12)
        return list(np.where(ok, np.log1p(np.exp(np.clip(z, -50, 50))), np.nan))
    lo, hi = float(q[ok].min()), float(q[ok].max())          # minmax
    return list(np.where(ok, (q - lo) / (hi - lo) if hi > lo else 0.0, np.nan))


def critic_weights(obs: list[Obs], names: list[str]) -> dict[str, float]:
    """CRITIC's decorrelation weights: c_j = Σ_k (1 − |ρ_jk|) over the Spearman correlations of the metrics' costs, normalised
    to mean 1. A metric that says what the others say counts less. Needs CRITIC_MIN observations."""
    y = np.array([[o.cost[n] for n in names] for o in obs], dtype=float)
    y = y[np.all(np.isfinite(y), axis=1)]
    if len(y) < CRITIC_MIN:
        raise HeimdallError(f"weights_by = \"critic\" needs {CRITIC_MIN} curves with every metric; there are {len(y)}",
                            hint="its correlations are noise below that; use weights_by = \"equal\"")
    ranks = np.argsort(np.argsort(y, axis=0), axis=0).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = np.nan_to_num(np.corrcoef(ranks, rowvar=False)) if len(names) > 1 else np.ones((1, 1))
    c = np.sum(1 - np.abs(rho), axis=1) if len(names) > 1 else np.ones(1)
    c = np.where(np.diag(np.atleast_2d(rho)) == 0, 0.0, c)
    total = c.sum()
    return {n: float(len(names) * v / total) if total > 0 else 1.0 for n, v in zip(names, c)}


def costs(obs: list[Obs], st: Settings) -> dict[str, float]:
    """Fill every observation's metric costs, category values and observable loss by the chain's first three steps
    (stats/chain.py); the metric weights used."""
    return fill(obs, st, _cost_column, critic_weights)


# ── the chain's steps ────────────────────────────────────────────────────────────────────────

#: A metric's expectation under a true curve, where it is fixed (`debias = true`): χ²/ndf is 1, a pull 0. The log
#: deviations' noise floor depends on the curve's own errors and is not here (Issues).
NULLS = {"chi2_ndf": 1.0, "chi2_sigma": 0.0, "tail_excess_sigma": 0.0}


def debiased(values: dict) -> dict:
    """`debias = true`: each value of `values` ({metric: value}) whose metric has a fixed null, less it. Shown beside
    the values; never in a cost (the thresholds already absorb the null, V254)."""
    return {name: v - NULLS[name] for name, v in values.items() if name in NULLS and v == v}


def _rms(pairs) -> float:
    """√(Σ w·c² / Σ w) over (w, c) in order: the ranking's own arithmetic, so the default chain is bit for bit today's."""
    return math.sqrt(sum(w * c * c for w, c in pairs) / sum(w for w, _ in pairs))


def over_metrics(by_category: dict, name: str) -> dict:
    """C[k]: each category's metric costs [(w, c)] by the mean `name`."""
    if name == "rms":
        return {k: _rms(v) for k, v in by_category.items()}
    return {k: means.evaluate(name, [c for _, c in v], [w for w, _ in v]) for k, v in by_category.items()}


def over_categories(categories: dict, name: str, weights: dict) -> float:
    """L[p,o]: an observable's category costs by the mean `name`, each category weighted by `weights` (1 when absent)."""
    if not categories:
        return math.nan
    given = [float(weights.get(k, 1.0)) for k in categories]
    if name == "rms" and all(w == 1.0 for w in given):
        return math.sqrt(sum(v * v for v in categories.values()) / len(categories))
    if name == "rms":
        return _rms(list(zip(given, categories.values())))
    return means.evaluate(name, list(categories.values()), given)


def fill(obs: list, st, cost_column, critic) -> dict:
    """Every observation's metric costs, categories and loss, by the chain's first three steps; the metric weights used
    (CRITIC's laid over them with weights_by = "critic"). `cost_column(name, group, st)` is a metric's costs over one
    observable's points; `critic(obs, names)` CRITIC's weights."""
    names = list(st.metrics)
    pools: dict = {}
    for o in obs:
        pools.setdefault((o.cell, o.page), []).append(o)
    for group in pools.values():
        for name in names:
            for o, c in zip(group, cost_column(name, group, st)):
                o.cost[name] = c
    weights = dict(st.metrics)
    if st.weights_by == "critic":
        learned = critic(obs, names)
        weights = {n: weights[n] * learned[n] for n in names}
    for o in obs:
        by_category: dict = {}
        for name in names:
            c = o.cost[name]
            if not math.isnan(c) and weights[name] > 0:
                by_category.setdefault(metrics.REGISTRY[name].category, []).append((weights[name], c))
        o.categories = over_metrics(by_category, st.over_metrics)
        o.loss = over_categories(o.categories, st.over_categories, st.category_weights)
    return weights


def decorrelated(obs: list) -> dict:
    """`objects_by = "decorrelated"`: each observable's factor, 1 / Σ_{o' ≠ o} |ρ(o, o')|, ρ Spearman's between two
    observables' losses over the points that have both (at least three); 1 where an observable has no partner. An
    observable that says what the others say counts less."""
    table: dict = {}
    for o in obs:
        if o.loss == o.loss:
            table.setdefault(o.page, {})[o.point] = o.loss
    pages = list(table)
    out = {}
    for a in pages:
        total, partners = 0.0, 0
        for b in pages:
            if a == b:
                continue
            shared = [p for p in table[a] if p in table[b]]
            if len(shared) < 3:
                continue
            x = np.argsort(np.argsort([table[a][p] for p in shared])).astype(float)
            y = np.argsort(np.argsort([table[b][p] for p in shared])).astype(float)
            if x.std() == 0 or y.std() == 0:
                continue
            total += abs(float(np.corrcoef(x, y)[0, 1]))
            partners += 1
        out[a] = 1.0 / total if partners and total > 0 else 1.0
    return out


def point_loss(good: list, st) -> float:
    """L[p]: a point's observable losses by `over_objects`, each weighted by its observable's weight."""
    return means.evaluate(st.over_objects, [o.loss for o in good], [o.weight for o in good])


def point_weight(values: dict, priors: dict) -> float:
    """A point's prior: the product over `priors` ({quantity: {tag: w}}) of its values' weights (1 where unnamed)."""
    out = 1.0
    for quantity, table in (priors or {}).items():
        out *= float(table.get(str(values.get(quantity)), 1.0))
    return out


def rank(rows: list[dict], settings=None, page_weights: dict | None = None, values: dict | None = None):
    """A set's rows ranked by the chain: `ranking.rank`, whose costs and losses are this module's."""
    from . import ranking
    return ranking.rank(rows, settings, page_weights, values)
