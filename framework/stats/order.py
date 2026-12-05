"""The order of a leaderboard (round 42 P4.4, S-12): the gates and vetoes, a board or one a stratum (`within`), ties to
three significant figures, the points short of observables (coverage any), and Pareto domination; each step's record."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING



from . import metrics
from .method import Choice, said

if TYPE_CHECKING:
    from .chain import Obs
    from .ranking import PointLoss, Ranking

def _fails(name: str, value) -> bool:
    """A gate's test: the value is finite and at the gate's level or more, or is +inf; NaN never fails."""
    if value is None or value != value:
        return False
    return value == math.inf or (math.isfinite(value) and value >= metrics.REGISTRY[name].gate)


def _reason(name: str, worst: float, failed: int, of: int) -> str:
    pages = f"on {failed} of {of} page{'s' if of != 1 else ''}"
    if name == "peak_bin_ratio":
        return f"a bin 10^{worst:.3g} × reference {pages}" if math.isfinite(worst) else f"a bin with an infinite ratio to its reference {pages}"
    if name == "yield_sign":
        return f"a yield of zero or less {pages}"
    if name == "veto_loss":
        return f"a page loss of up to {worst:.3g} {pages}"
    return f"{name} up to {worst:.3g} {pages}"


def gated(result: Ranking, obs: list[Obs], groups: dict) -> tuple:
    """Mark each point's failed pages, its veto and its reason; the record's Gates stage."""
    st = result.settings
    stage = []
    if st.gates is False:
        stage.append(Choice("gates", False, st.source("gates"),
                            "No page is rejected outright; a bad page counts through its cost alone. (When on: a page past a "
                            "metric's gate vetoes its point, which then ranks after every point with no vetoed page.)"
                            if st.veto_loss is None else "No gate metric is applied; veto_loss alone vetoes.", lead="Gates: off"))
    elif st.gates is not True:
        stage.append(Choice("gates", list(st.gates), st.source("gates"), "Only these gate metrics are applied.",
                            lead=f"Gates: {said(list(st.gates))}"))
    used = []
    for name in st.gate_ids():
        level = metrics.REGISTRY[name].gate
        if not any(name in o.row for o in obs):
            stage.append(Choice(f"gate {name}", level, "table", f"not evaluated: no `{name}` column (a table written before format 3)"))
            continue
        used.append(name)
        stage.append(Choice(f"gate {name}", level, "registry", f"a page fails at {name} ≥ {level:g} (or +inf); a missing value never fails"))
    if st.veto_loss is not None:
        stage.append(Choice("veto_loss", st.veto_loss, st.source("veto_loss"), "a page whose loss is above it fails as a gate's does"))
    by_point = {(p.cell, p.point): p for p in result.points}
    for key, group in groups.items():
        p = by_point[key]
        failed: set = set()
        reasons = []
        checks = [(name, lambda o, n=name: o.row.get(n)) for name in used]
        if st.veto_loss is not None:
            checks.append(("veto_loss", lambda o: o.loss))
        for name, value_of in checks:
            bad = [o for o in group if (_fails(name, value_of(o)) if name != "veto_loss" else value_of(o) > st.veto_loss)]
            if bad:
                failed |= {o.page for o in bad}
                reasons.append(_reason(name, max(value_of(o) for o in bad), len(bad), len(group)))
        p.failed_pages, p.vetoed, p.gate_reason = len(failed), bool(failed), "; ".join(reasons)
    for p in result.points:
        if p.vetoed:
            stage.append(Choice(f"vetoed {p.cell + '/' if len(result.cells) > 1 else ''}{p.point}", p.failed_pages, "table", p.gate_reason))
    return tuple(stage)


def _boards(cells: list) -> tuple[bool, str]:
    """One leaderboard, or one a cell: a row's `cell` is its point's stratum when the set declares `within` (A9), and
    strata are never ranked together, whatever their observables (no rule judges two cells alike by their objects)."""
    if len(cells) <= 1:
        return True, "one leaderboard"
    return False, f"a leaderboard each of {len(cells)} strata ({', '.join(c or '–' for c in cells)}): a point ranked in its own"


def ordered(result: Ranking, obs: list[Obs]) -> tuple:
    """Put the points in rank order and number the passing ones; the record's Order stage. The key: passing points with a
    loss, then those with no scored page, then the vetoed (fewer failed pages first); then the loss (NaN last), then the
    name. Losses equal to three significant figures share a rank: 1, 2, 2, 4."""
    result.flat, why = _boards(result.cells)

    def key(p: PointLoss):
        group = 2 if p.vetoed else 1 if p.loss != p.loss else 0
        return (group, p.failed_pages if p.vetoed else 0, math.inf if p.loss != p.loss else p.loss, p.point)
    bands = [result.points] if result.flat else [[p for p in result.points if p.cell == c] for c in result.cells]
    ordered = []
    for band in bands:
        band = sorted(band, key=key)
        last, place = None, 0
        for i, p in enumerate(band, 1):
            if p.vetoed or p.loss != p.loss:
                p.rank = None
                continue
            shown = f"{p.loss:.3g}"
            place = place if shown == last else i
            p.rank, last = place, shown
        ordered += band
    result.points[:] = ordered
    return (Choice("rule", "passing points by loss; then points with no scored page; then the vetoed, fewer failed pages first, "
                           "then by loss", "default",
                   "Points are ranked by loss, lowest first. After them come points with no page that could be scored; then "
                   "vetoed points, those with fewer rejected pages first, then by loss. A low loss never lifts a vetoed point "
                   "above one that is not.", lead="Order of the leaderboard"),
            Choice("ties", "equal to 3 significant figures share a rank (1, 2, 2, 4), tied points by name", "default",
                   "Losses equal to three significant figures share a rank (1, 2, 2, 4), and are listed by name.", lead="Ties"),
            Choice("boards", "one" if result.flat else "a stratum each", "table", why),
            *_short(result))


def _short(result: Ranking) -> tuple:
    """Coverage `any` (A8): the points ranked over fewer observables than their leaderboard holds, marked (E3)."""
    short = [p for p in result.points if 0 < p.n_pages < p.of_pages]
    if not short:
        return ()
    named = [f"{p.cell + '/' if len(result.cells) > 1 else ''}{p.point} ({p.n_pages} of {p.of_pages})" for p in short]
    return (Choice("short of observables", named, "table",
                   "Coverage any: each is ranked over the observables it has, its loss their mean; a loss over fewer "
                   "observables is not the others' over all, so it is marked in the leaderboard (observables n of N).",
                   lead="Points short of observables"),)


def mark_dominated(result: Ranking) -> None:
    """A point is dominated when another in its cell is no worse on every category and better on one (Pareto)."""
    for p in result.points:
        mine = p.categories
        p.dominated = any(q is not p and q.cell == p.cell and q.categories and all(
            q.categories.get(k, math.inf) <= v for k, v in mine.items()) and any(q.categories.get(k, math.inf) < v for k, v in mine.items())
            for q in result.points) if mine else None
