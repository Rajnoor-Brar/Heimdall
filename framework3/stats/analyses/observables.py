"""Each observable's own leaderboard and marginals: a point's loss on it alone. (Moved from stats/ranking.py, round 42 P4.4.)"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from core.primitives.errors import HeimdallError

from .marginals import marginals

if TYPE_CHECKING:
    from ..ranking import Ranking


#: page_board's columns, a page's csv's (design 16 item 12).
PAGE_COLUMNS = ("place", "point", "stratum", "loss", "rank")


def page_board(ranked: "Ranking", page: str) -> list[dict]:
    """Item 12 (round 26 C.2): one page's leaderboard: each point compared there, by its loss on that page (the ranking's
    page losses, PointLoss.pages), lowest first, with its place on the page and its rank on the set's leaderboard
    (None: vetoed). Nothing new is computed."""
    found = sorted(((p.pages[page], p) for p in ranked.points if page in p.pages and p.pages[page] == p.pages[page]),
                   key=lambda t: (t[0], t[1].rank if t[1].rank is not None else math.inf))
    return [{"place": place, "point": p.point, "stratum": p.stratum, "loss": loss, "rank": p.rank}
            for place, (loss, p) in enumerate(found, 1)]


def page_marginals(ranked: "Ranking", page: str, values: dict) -> list:
    """Item 12: one page's marginals, the set's marginal rule (`marginals`, its settings) over that page's losses in
    place of the points' own; [] without values, or where the page varies none of the quantities asked."""
    from dataclasses import replace
    points = [replace(p, loss=p.pages[page]) for p in ranked.points if page in p.pages]
    if not values or not points:
        return []
    try:
        return marginals(points, values, ranked.settings)[0]
    except HeimdallError:                                   # [ranking].by names a quantity this page does not vary
        return []


def pages_of(ranked: "Ranking") -> list[str]:
    """The pages the ranking compared points on, in the order met."""
    return list(dict.fromkeys(page for p in ranked.points for page in p.pages))
