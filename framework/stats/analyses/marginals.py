"""Marginals: what one value of a quantity does, matched against its peers; each value's key metrics; the record's stage. (Moved from stats/ranking.py, round 42 P4.4.)"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from core.primitives.errors import HeimdallError

from .. import chain, means
from ..method import Choice
from ..settings import Settings

if TYPE_CHECKING:
    from ..ranking import Ranking


EFFECT_FORMULA = (r"\ell(p) = \ln\bigl(\delta + L(p)\bigr), \qquad "                                       # marginals()
                  r"E = \mathrm{trimmed\ mean}_g \bigl[\overline{\ell}_v(g) - \overline{\ell}(g)\bigr], \qquad \mbox{shown: } e^{E}",
                  "ℓ(p) = ln(δ + L(p)) ; E = trimmed mean over the peer groups g of [ mean ℓ of the value's points in g − "
                  "mean ℓ of all g's points ] ; shown: e^E")


TRIM_FORMULA = (r"g = \max\bigl(1, \lfloor \alpha n \rfloor\bigr) \mbox{ when } n \ge 3,\ n \ge n_{\min} \mbox{ and } \alpha > 0;"
                r" \mbox{ else } g = 0",                                                             # means.trim_count
                "g = max(1, ⌊α n⌋) when n ≥ 3, n ≥ trim_min and α > 0; else g = 0")


DELTA = 0.01            # a point's log loss is ln(δ + L): finite for a point within good everywhere


BROKEN = 1.0            # an integrity cost above this, past its bad threshold, makes a point broken (thresholds cost)


def is_broken(p, st: Settings) -> bool:
    """Whether a point is broken: under the thresholds cost, its integrity category's cost over its pages is past bad."""
    return st.cost == "thresholds" and p.categories.get("integrity", 0.0) > BROKEN


@dataclass(frozen=True)
class MarginalRow:
    value: str
    n: int                  # matched strata this value has a loss in
    g: int                  # trimmed from each end
    vetoed: int             # the slice's vetoed points, out of every number
    broken: int             # the slice's broken points (integrity past bad, not vetoed), out of every number too
    unmatched: int          # strata of the slice where no other value survives
    effect: float           # E_v, in ln: the trimmed mean of ℓ(p) − ℓ̄(stratum); NaN when n = 0
    effect_se: float
    level: float            # M_v: the trimmed mean of ℓ(p) over the slice
    best: float             # the lowest loss over the slice (vetoed and broken points out), untrimmed; NaN for none
    best_point: str         # whose it is
    vs_best: float          # the trimmed mean of the paired differences against the best row; 0 for the best
    vs_best_se: float
    same_as_best: bool
    mark: str               # "", "one peer group", "n = 2: not robust", or why there is no number


@dataclass(frozen=True)
class Marginal:
    quantity: str
    rows: tuple             # MarginalRow, ordered by effect, rows without one last
    strata: tuple           # the other varied quantities the strata are made of
    headline: str
    confounded: str = ""    # today's sentence, for a quantity with no matched stratum


def varied(values: dict, ranked: set | None = None) -> dict[str, list[str]]:
    """The quantities with at least two values among the points (those in `ranked`, when given): {quantity: its values, in the order met}."""
    seen: dict[str, dict] = {}
    for point, chosen in values.items():
        if ranked is not None and point not in ranked:
            continue
        for quantity, value in chosen.items():
            seen.setdefault(quantity, {})[str(value)] = None
    return {a: list(v) for a, v in seen.items() if len(v) >= 2}


def _confounded(quantity: str, every: dict[str, list[str]], values: dict, points: set) -> list[str]:
    """For `quantity`, which values of the other varied quantities are not spread evenly over its values: each point counts once."""
    out = []
    mine = every[quantity]
    for b, b_values in every.items():
        if b == quantity:
            continue
        for bv in b_values:
            count = {a: sum(1 for p in points if values[p].get(quantity) == a and values[p].get(b) == bv) for a in mine}
            have = [a for a, n in count.items() if n]
            if len(have) < len(mine):
                out.append(f"{b} = {bv} only with {quantity} = {', '.join(have)}" if have else f"{b} = {bv} has no point")
            elif len(set(count.values())) > 1:
                out.append(f"{b} = {bv} has unequal numbers of points over {quantity}'s values")
    return out


def _ell(loss: float) -> float:
    return math.log(DELTA + loss)


def _shown_ratio(x: float) -> str:
    return f"×{math.exp(x):.2f}" if math.isfinite(x) else "–"


def marginals(points: list, values: dict, settings: Settings) -> tuple[list, tuple]:
    """For each quantity in `settings.by` (every varied one when it names none, in the order met), a row a value: its matched
    effect E (the trimmed mean of ℓ(p) − ℓ̄(stratum) over the slice's points whose stratum holds another value), its level M
    (the trimmed mean of ℓ over the slice), its best point's loss untrimmed (the slice's lowest) and the paired test against
    the best row; vetoed and broken points are out and
    counted. ℓ = ln(δ + L), a stratum a point's values on the other varied quantities. (the Marginals, the record's
    Marginals stage)."""
    alpha, least = settings.trim, settings.trim_min
    known = [p for p in points if p.point in values and p.loss == p.loss]
    broken = {id(p) for p in known if not p.vetoed and is_broken(p, settings)}
    every = varied(values, {p.point for p in known})
    names = list(settings.by) or list(every)
    for quantity in names:
        if quantity not in every:
            raise HeimdallError(f"[ranking].by: '{quantity}' is not a quantity these points vary",
                                hint=("quantities varied: " + ", ".join(every)) if every else "no quantity is varied among the ranked points")
    out, floored = [], {}                                 # (quantity, value) → what the floor left untrimmed
    prior = {p.point: chain.point_weight(values[p.point], settings.priors) for p in known} if settings.priors else None

    def average(ps_or_ells, ws=None):                    # a mean over points: np.mean, or by their priors (A7)
        return float(np.mean(ps_or_ells)) if ws is None else float(np.average(ps_or_ells, weights=ws)) if sum(ws) > 0 \
            else math.nan
    for quantity in names:
        others = tuple(q for q in every if q != quantity)
        stratum = {p.point: tuple(str(values[p.point].get(q)) for q in others) for p in known}
        alive = [p for p in known if not p.vetoed and id(p) not in broken]
        members: dict = {}
        for p in alive:
            members.setdefault(stratum[p.point], []).append(p)
        mean_of = {r: average([_ell(p.loss) for p in ps], [prior[p.point] for p in ps] if prior else None)
                   for r, ps in members.items()}
        per_value = {}                                    # value → {stratum: the mean ℓ of its points there}
        rows = []
        for value in every[quantity]:
            mine = [p for p in known if str(values[p.point].get(quantity)) == value]
            slice_ = [p for p in mine if not p.vetoed and id(p) not in broken]
            cells: dict = {}
            weighed: dict = {}
            for p in slice_:
                cells.setdefault(stratum[p.point], []).append(_ell(p.loss))
                weighed.setdefault(stratum[p.point], []).append(prior[p.point] if prior else 1.0)
            per_value[value] = {r: average(v, weighed[r] if prior else None) for r, v in cells.items()}
            matched = {r: average([v - mean_of[r] for v in vs], weighed[r] if prior else None)
                       for r, vs in cells.items() if len(members[r]) >= 2}
            by_points = [float(len(cells[r])) for r in matched] if settings.stratum_weights == "points" else None
            effect = means.trimmed_se(list(matched.values()), alpha, least, weights=by_points)
            level = means.trimmed_se([_ell(p.loss) for p in slice_], alpha, least,
                                     weights=[prior[p.point] for p in slice_] if prior else None)
            for counted, what in ((effect.n, "peer groups"), (level.n, "points")):
                if alpha and 3 <= counted < least:
                    floored.setdefault((quantity, value), []).append(
                        f"not trimmed: {counted} {what}, fewer than trim_min = {least}")
            gone = len(mine) - len(slice_)
            fell = sum(1 for p in mine if id(p) in broken)
            top = min(slice_, key=lambda p: p.loss, default=None)          # the developer's word: the best, untrimmed
            n = effect.n
            if n == 0:
                why = "vetoed or broken" if fell and gone > fell else "broken" if fell else "vetoed"
                mark = (f"every point {why} ({gone} of {len(mine)})" if mine and not slice_ else "no peer group holds another value")
            else:
                mark = "one peer group" if n == 1 else "n = 2: not robust" if n == 2 else ""
            rows.append(dict(value=value, n=n, g=effect.g, vetoed=gone - fell, broken=fell, unmatched=len(cells) - len(matched),
                             effect=effect.mean, effect_se=effect.se, level=level.mean, mark=mark,
                             best=top.loss if top else math.nan, best_point=top.point if top else ""))
        matched_any = any(r["n"] for r in rows)
        key = "effect" if matched_any else "level"
        rows.sort(key=lambda r: (r[key] != r[key], r[key] if r[key] == r[key] else 0.0))
        best = rows[0]["value"] if rows and rows[0][key] == rows[0][key] else None
        done = []
        for r in rows:
            if best is None or r[key] != r[key]:
                done.append(MarginalRow(**r, vs_best=math.nan, vs_best_se=math.nan, same_as_best=False))
                continue
            if r["value"] == best:
                done.append(MarginalRow(**r, vs_best=0.0, vs_best_se=0.0, same_as_best=True))
                continue
            shared = [per_value[r["value"]][k] - per_value[best][k] for k in per_value[r["value"]] if k in per_value[best]]
            d = means.trimmed_se(shared, alpha, least)
            same = d.se == d.se and abs(d.mean) <= 2 * d.se
            done.append(MarginalRow(**r, vs_best=d.mean, vs_best_se=d.se, same_as_best=same))
        confounded = "" if matched_any else "; ".join(_confounded(quantity, every, values, {p.point for p in known}))
        out.append(Marginal(quantity, tuple(done), others, _headline(quantity, done, key, sum(r.broken for r in done)), confounded))
    return out, _marginals_stage(settings, out, floored)


def key_metrics(result: "Ranking", values: dict, marginal: "Marginal", names) -> dict[str, dict[str, float]]:
    """The key metrics under a marginal: for each of its values (in its order), each metric of `names` as the median over the
    value's points of each point's median over its pages (`Point.values`); NaN when none of them has a number."""
    out = {}
    for row in marginal.rows:
        mine = [p for p in result.points if str(values.get(p.point, {}).get(marginal.quantity)) == row.value]
        out[row.value] = {}
        for name in names:
            found = [v for p in mine if (v := p.values.get(name, math.nan)) == v]
            out[row.value][name] = float(np.median(found)) if found else math.nan
    return out


def _headline(quantity: str, rows: list, key: str, broken: int = 0) -> str:
    """A quantity's headline: the best value, its ratio to the next, the peer groups it holds, those indistinguishable from it,
    and how many broken points it leaves out."""
    ranked = [r for r in rows if getattr(r, key) == getattr(r, key)]
    left = f"; {broken} broken point{'s' if broken != 1 else ''} left out (integrity past bad)" if broken else ""
    if not ranked:
        return f"{quantity}: no value has a loss that is not vetoed or broken" if broken else f"{quantity}: no value has a loss that is not vetoed"
    best = ranked[0]
    if len(ranked) == 1:
        return f"{quantity}: {best.value} alone has a loss" + left
    nxt = ranked[1]
    against = -nxt.vs_best if key == "effect" else best.level - nxt.level
    line = f"{quantity}: {best.value}, {_shown_ratio(against)} against {nxt.value}"
    line += f", {best.n} peer groups" if key == "effect" else ", by level alone: no peer group holds two values"
    same = [r.value for r in ranked[1:] if r.same_as_best]
    return line + (f"; indistinguishable from the best: {', '.join(same)}" if same else "") + left


def _marginals_stage(settings: Settings, found: list, floored: dict | None = None) -> tuple:
    stage = [Choice("by", list(settings.by) or "every varied quantity", settings.source("by"), "the quantities whose marginals are shown"),
             Choice("trim", settings.trim, settings.source("trim"),
                    (f"Of the n peer groups, the ⌊{settings.trim:g} n⌋ highest (at least one) and as many lowest are set aside "
                     f"before the mean, so one odd group cannot move it; a value's typical loss trims its points alike. Below "
                     f"trim_min = {settings.trim_min} values, or 3, nothing is set aside. The standard error is the trimmed "
                     f"mean's (Tukey and McLaughlin).") if settings.trim else
                    "α = 0: nothing is set aside, the plain mean; its standard error.", *TRIM_FORMULA, lead="Trimming"),
             Choice("trim_min", settings.trim_min, settings.source("trim_min"),
                    "fewer values than this and nothing is trimmed: the plain mean"),
             *([Choice("priors", settings.priors, settings.source("priors"),
                       "Where points are averaged, each weighs the product of its values' priors (1 where unnamed); never "
                       "a point's own loss.")] if settings.priors else []),
             *([Choice("stratum_weights", settings.stratum_weights, settings.source("stratum_weights"),
                       "Each peer group weighs its number of points in a value's mean, rather than once.")]
               if settings.stratum_weights != "peer" else []),
             Choice("δ", DELTA, "default", f"Losses are compared as ratios, so the log of the loss is averaged: ln(δ + L). "
                    f"δ = {DELTA:g} keeps the log finite for a loss of 0.", lead="Why a log"),
             Choice("order", "the matched effect E", "default",
                    "Take one value of a quantity. Each of its points has peers: the points equal to it in every other varied "
                    "quantity, which differ only in this one; together they are its peer group. A point's relative loss is how far "
                    "its log loss is from its peer group's mean. × vs peers is e raised to the trimmed mean, over the value's peer "
                    "groups, of its points' relative losses in each: 0.8 means this value's points lose about 20 % less than "
                    "their peers. A peer group of one point is not counted. typical loss is e raised to the trimmed mean of the "
                    "value's own log losses, unmatched; it orders a quantity whose values have no peers.",
                    *EFFECT_FORMULA, lead="Marginals: what one value of a quantity does"),
             Choice("against the best", "paired", "default",
                    "Each value is compared with the best one, peer group by peer group, over the groups both have, the "
                    "differences trimmed. \"Same as best\" means within 2 standard errors. Each value is one test; with many "
                    "values some will pass by chance.", lead="Against the best value"),
             Choice("vetoed", "out", "default", "A vetoed point is in no marginal, and no peer group's mean; each row counts "
                    "how many of its own were.", lead="Vetoed points: out"),
             Choice("broken", "out" if settings.cost == "thresholds" else "none counted", "default",
                    (f"A point whose integrity cost is past bad (above {BROKEN:g}, a cost's value at its bad threshold, over "
                     "its pages) is broken: gates on or off, it is in no marginal and no peer group's mean, so its noise hides "
                     "no real effect. The leaderboard still ranks it; each row counts how many of its own were.")
                    if settings.cost == "thresholds" else
                    f"cost = \"{settings.cost}\" has no bad threshold, so no point is counted broken.", lead="Broken points: out"),
             Choice("key metrics", "median of medians", "default",
                    "the median over this value's points of each point's median over its pages; a plain level, not matched "
                    "against peers as the marginal above is")]
    for m in found:
        stage.append(Choice(f"strata of {m.quantity}", list(m.strata) or ["none"], "table",
                            (f"Points equal in {', '.join(m.strata)}. " if m.strata else "No other quantity varies. ")
                            + "; ".join(f"{r.value}: {r.n} group{'s' if r.n != 1 else ''}, {r.g} set aside each end, "
                                        f"{r.vetoed} vetoed, {r.broken} broken, {r.unmatched} with no peer"
                                        + "".join(f", {said}" for said in (floored or {}).get((m.quantity, r.value), []))
                                        for r in m.rows) + ".", lead=f"Peer groups of {m.quantity}"))
    return tuple(stage)
