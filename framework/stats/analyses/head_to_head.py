"""One page's points as matches: each pair's costs side by side. (Moved from stats/ranking.py, round 42 P4.4.)"""

from __future__ import annotations


from core.primitives.errors import HeimdallError

from ..chain import costs, observations
from ..settings import Settings, settings_of


def head_to_head(rows: list[dict], page: str, st: Settings | None = None) -> dict:
    """The curves of one page pairwise: for each pair (a, b) the loss difference and each metric's cost difference (a − b;
    negative: a is better). No wins are counted. `page` is the table's page name, or `stratum/object` of it."""
    st = st or settings_of()
    chosen = [r for r in rows if r["page"] == page or f"{r['stratum']}/{r.get('object', '').rsplit('/', 1)[-1]}" == page]
    if not chosen:
        raise HeimdallError(f"no page '{page}' in the table", hint="pages: " + ", ".join(sorted({r["page"] for r in rows})[:8]))
    obs = observations(chosen, st)
    if not obs:
        raise HeimdallError(f"page '{page}' has no curve to compare")
    costs(obs, st)
    pairs = []
    for i, a in enumerate(obs):
        for b in obs[i + 1:]:
            pairs.append({"a": a.point, "b": b.point, "loss": a.loss - b.loss,
                          "metrics": {n: a.cost[n] - b.cost[n] for n in st.metrics}})
    return {"page": chosen[0]["page"], "points": [o.point for o in obs], "pairs": pairs,
            "losses": {o.point: o.loss for o in obs}}


def matched_pages(rows: list[dict], want: str | None) -> list[str]:
    """The pages `[ranking].head_to_head` names, in the rows' order: every page with a curve for "all", else those whose name
    or "<stratum>/<object>" (the object's short name) is `want`; none when unset."""
    if not want:
        return []
    pages = list(dict.fromkeys(r["page"] for r in rows if not r["is_reference"]))
    if want == "all":
        return pages
    named = {r["page"] for r in rows if r["page"] == want or f"{r['stratum']}/{str(r.get('object', '')).rsplit('/', 1)[-1]}" == want}
    return [p for p in pages if p in named]
