"""A colour scale's range (round 44 P2, K11, V557): one rule for every colour scale, a page's heat map, a sweep's curves
and stats' views alike.

The range is the values' least to greatest (a shared scale: the union of its panels' values), floored by `min_spread`:
an absolute number (`0.5`: the scale spans at least 0.5) or a percentage of the larger end's magnitude, max(|lo|, |hi|)
(`"1%"`). A narrower range is widened to the floor, centred on the values' midpoint; a wider one is untouched.
Then clipped to its kind: a loss or a cost never below 0, a share within 0–1, a correlation within −1–1, the range
shifted rather than cut while it fits. A diverging scale (a `centre`, a correlation's 0) widens symmetrically about it.
On a log scale the floor is a percentage only, read as a factor (`"1%"`: hi/lo at least 1.01), centred on the geometric
midpoint. Values all equal with no floor to widen them: ±10 %, (−1, 1) about 0. A widened range says so: `said`,
the footer's line.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

KINDS = ("loss", "cost", "correlation", "share", "value")
#: Each kind's bounds: the range is kept within them, shifted while it fits.
BOUNDS = {"loss": (0.0, math.inf), "cost": (0.0, math.inf), "share": (0.0, 1.0), "correlation": (-1.0, 1.0),
          "value": (-math.inf, math.inf)}
#: A kind's diverging centre, where it has one.
CENTRES = {"correlation": 0.0}
EQUAL = 0.1                                          # values all equal and no floor: ±10 %


@dataclass(frozen=True)
class Range:
    lo: float
    hi: float
    widened: bool = False
    said: str = ""                                   # the footer's line when widened, else ""


def spread_of(given) -> tuple[str, float] | None:
    """`min_spread` read: ("abs", x) for a number, ("pct", p) for "<p>%", None for off (None, false, 0); a ValueError
    naming what it got otherwise."""
    if given is None or given is False or (isinstance(given, (int, float)) and not isinstance(given, bool) and given == 0):
        return None
    if isinstance(given, (int, float)) and not isinstance(given, bool):
        if given < 0 or not math.isfinite(given):
            raise ValueError(f"min_spread is a number 0 or more, or \"<p>%\": got {given!r}")
        return "abs", float(given)
    if isinstance(given, str) and given.endswith("%"):
        try:
            p = float(given[:-1])
        except ValueError:
            p = math.nan
        if math.isfinite(p) and p >= 0:
            return ("pct", p) if p else None
    raise ValueError(f"min_spread is a number 0 or more, or \"<p>%\": got {given!r}")


def least_of(look: dict, kind: str):
    """A stats look's least spread for `kind`: its `[scale.kind.<kind>] min_spread`, else (false) `[scale] min_spread`."""
    table = look.get("scale", {})
    own = table.get("kind", {}).get(kind, {}).get("min_spread", False)
    return own if own is not False else table.get("min_spread", False)


def _g(x: float) -> str:
    return f"{x:.4g}"


def range_of(values, kind: str = "value", min_spread=None, log: bool = False, centre: float | None = None) -> Range:
    """The colour range of `values` (finite ones; on a log scale those above 0) for a scale of `kind`: see the module
    note. No value: (0, 1), on a log scale (0.1, 1)."""
    if kind not in KINDS:
        raise ValueError(f"no colour scale kind '{kind}': {', '.join(KINDS)}")
    spread = spread_of(min_spread)
    if log and spread and spread[0] == "abs":
        raise ValueError(f"a log scale's min_spread is a percentage, read as a factor: got {min_spread!r}")
    have = [float(v) for v in values if v is not None and math.isfinite(float(v)) and (float(v) > 0 or not log)]
    if not have:
        return Range(0.1, 1.0) if log else Range(0.0, 1.0)
    lo, hi = min(have), max(have)
    if log:
        return _log(lo, hi, spread)
    centre = CENTRES.get(kind) if centre is None else centre
    need, why = 0.0, ""
    if spread:
        need = spread[1] if spread[0] == "abs" else spread[1] / 100 * max(abs(lo), abs(hi))
        why = _g(need) if spread[0] == "abs" else f"{_g(need)} = {spread[1]:g} % of {_g(max(abs(lo), abs(hi)))}"
    span, lo_, hi_, said = hi - lo, lo, hi, ""
    least = f"colour scale widened to its least spread, {why}; the values span {_g(hi - lo)}"
    if centre is not None:                            # diverging: symmetric about its centre
        half = max(abs(lo - centre), abs(hi - centre))
        if 2 * half < need:
            half, said = need / 2, least
        if half == 0:
            half = EQUAL * abs(centre) if centre else 1.0
            said = f"colour scale set to {_g(centre)} ± {_g(half)}: the values are all {_g(lo)}"
        lo_, hi_ = centre - half, centre + half
    else:
        if span < need:
            mid = (lo + hi) / 2
            lo_, hi_, said = mid - need / 2, mid + need / 2, least
        if hi_ == lo_:
            lo_, hi_ = (lo - EQUAL * abs(lo), hi + EQUAL * abs(hi)) if lo else (-1.0, 1.0)
            said = f"colour scale widened {'±10 %' if lo else 'to ±1'}: the values are all {_g(lo)}"
    lo_, hi_ = _within(lo_, hi_, *BOUNDS[kind])
    widened = bool(said)
    return Range(lo_, hi_, widened, said)


def _within(lo: float, hi: float, floor: float, ceiling: float) -> tuple[float, float]:
    """(lo, hi) moved inside [floor, ceiling], shifted while it fits, cut where it does not."""
    if lo < floor:
        lo, hi = floor, hi + (floor - lo)
    if hi > ceiling:
        lo, hi = lo - (hi - ceiling), ceiling
    return max(lo, floor), min(hi, ceiling)


def _log(lo: float, hi: float, spread) -> Range:
    """A log scale's range: the floor a factor, centred on the geometric midpoint; equal values ×/÷ 1.1."""
    if spread and hi / lo < 1 + spread[1] / 100:
        g, f = math.sqrt(lo * hi), math.sqrt(1 + spread[1] / 100)
        return Range(g / f, g * f, True, f"colour scale widened to its least spread, a factor {1 + spread[1] / 100:g} "
                                         f"({spread[1]:g} %); the values span a factor {hi / lo:.4g}")
    if hi == lo:
        return Range(lo / (1 + EQUAL), hi * (1 + EQUAL), True, f"colour scale widened ×/÷ 1.1: the values are all {_g(lo)}")
    return Range(lo, hi)
