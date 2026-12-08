"""Each varied quantity's values, each its best points by loss with their rank. (Moved from stats/ranking.py, round 42 P4.4.)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .marginals import varied

if TYPE_CHECKING:
    from ..ranking import Ranking


#: best_by_value's columns, in its csv's order (design 16 item 11).
BEST_COLUMNS = ("quantity", "value", "place", "point", "stratum", "loss", "rank")


def best_by_value(ranked: "Ranking", values: dict, n: int = 5) -> list[dict]:
    """Item 11 (round 26 C.1): for each quantity the ranked points vary and each of its values, in the order met, its `n`
    best points by loss: the ranked ones (not vetoed, a loss), lowest loss first, each with its place among that value's
    points (1 to n), its stratum, its loss and its rank on the leaderboard. A view of the ranking's own numbers: nothing new
    is computed."""
    good = sorted((p for p in ranked.points if p.rank is not None and p.loss == p.loss and p.point in values),
                  key=lambda p: (p.loss, p.rank))
    out = []
    for quantity, chosen in varied(values, {p.point for p in good}).items():
        for value in chosen:
            mine = [p for p in good if str(values[p.point].get(quantity)) == value][:max(1, int(n))]
            out += [{"quantity": quantity, "value": value, "place": place, "point": p.point, "stratum": p.stratum, "loss": p.loss,
                     "rank": p.rank} for place, p in enumerate(mine, 1)]
    return out
