"""An axis's scale (Transform.hh:398-447): linear, log, symlog (base 10, linear within ± its half-width, matplotlib's
linscale 1) or logit (log10(v / (1 − v))). Ticks are matplotlib's own locators', never computed here."""

from __future__ import annotations

import math
from dataclasses import dataclass

from painter.engine import cmath
from painter.engine.series import Series

_C = 1 / (1 - 0.1)                  # matplotlib's linscale 1, over base 10


def symlog(v: float, t: float) -> float:
    a = abs(v)
    return v * _C if a <= t else math.copysign(t * (_C + cmath.log10(a / t)), v)


def symexp(u: float, t: float) -> float:
    a = abs(u)
    return u / _C if a <= t * _C else math.copysign(t * cmath.pow(10.0, a / t - _C), u)


def logit(v: float) -> float:
    return cmath.log10(v / (1 - v))


def expit(u: float) -> float:
    return 1 / (1 + cmath.pow(10.0, -u))


@dataclass(frozen=True)
class Scale:
    kind: str = "linear"
    linear: float = 1.0

    @property
    def transformed(self) -> bool:
        return self.kind in ("symlog", "logit")

    def to(self, v: float) -> float:
        if self.kind == "symlog":
            return symlog(v, self.linear)
        if self.kind == "logit":
            return logit(min(max(v, 1e-15), 1 - 1e-15))          # past (0, 1): the frame's edge
        return v

    def back(self, u: float) -> float:
        return symexp(u, self.linear) if self.kind == "symlog" else expit(u) if self.kind == "logit" else u

    def holds(self, v: float) -> bool:
        return self.kind != "logit" or 0 < v < 1


def scale_of(style: str, log: bool, linear: float) -> Scale:
    """An axis's scale from its style's `scale` ("auto": the page's log flag) and axes.symlog_linear."""
    return Scale(("log" if log else "linear") if style == "auto" else style, linear)


def scaled(s: Series, x: Scale, y: Scale) -> Series:
    """A series in transformed coordinates: x its edges, y its values and band; `err` the distance below and `err_hi`
    above. A logit value outside (0, 1) is void."""
    if x.transformed:
        s = s.but(lo=[x.to(v) for v in s.lo.tolist()], hi=[x.to(v) for v in s.hi.tolist()])
    if not y.transformed:
        return s
    values, errs = s.y.tolist(), s.err.tolist()
    out, below, above = list(values), list(errs), [0.0] * len(values)
    band_lo, band_hi = s.band_lo.tolist(), s.band_hi.tolist()
    for i, v in enumerate(values):
        e = errs[i] if math.isfinite(errs[i]) else 0.0
        if not math.isfinite(v) or not y.holds(v):
            out[i] = math.nan
            continue
        at = y.to(v)
        out[i], below[i], above[i] = at, at - y.to(v - e), y.to(v + e) - at
        if band_lo:
            band_lo[i], band_hi[i] = y.to(band_lo[i]), y.to(band_hi[i])
    return s.but(y=out, err=below, err_lo=below, err_hi=above, band_lo=band_lo, band_hi=band_hi)
