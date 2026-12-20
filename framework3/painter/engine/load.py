"""A curve read from a YODA file, as App_yd2rt converted it and Paint loaded it (Draw.hh `load`, App_yd2rt.cc).

* an Estimate1D: each bin's value (0 where it is not finite) and its error, the mean of its total error's
  |down| and |up| (0 where that is not finite);
* a Histo1D: each bin's sum of weights and √|sum of squared weights| (no division by the width);
* a Scatter2D: each point's x − |x down| to x + x up, its y, its error the mean of |y down| and y up (Q20);
* a Counter or an Estimate0D: one bin, [0, 1].
* a discrete axis (round 27): a `BinnedHisto<s>` or `BinnedEstimate<s>` bin i at [i − ½, i + ½] with its name in
  `categories`; a `BinnedHisto<i>` or `BinnedEstimate<i>` value n at [n − ½, n + ½], `integer`. Values and errors as
  the histogram's or the estimate's above.

A /RAW twin gives each bin's raw entries (`numEntries`), for min_entries. Each file is read once a drawing: `Reader`.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from core.primitives.errors import HeimdallError

from painter.engine.series import Series


def _finite(v: float) -> float:
    return v if math.isfinite(v) else 0.0


class Reader:
    """Every YODA file read once, kept by its path and mtime: `objects(path)` is its {YODA path: object}."""

    def __init__(self):
        self._read: dict[tuple[str, int], dict] = {}

    def objects(self, path) -> dict:
        import yoda
        path = Path(path)
        key = (str(path), path.stat().st_mtime_ns)
        if key not in self._read:
            self._read[key] = yoda.read(str(path))
        return self._read[key]

    def get(self, path, name: str):
        found = self.objects(path).get(name)
        if found is None:
            raise HeimdallError(f"{path} has no {name}", where=str(path))
        return found


def _stat(obj) -> dict:
    """An Estimate's statistical errors below and above (round 32 C1), where every bin carries a `stat` source; else
    none (empty)."""
    bins = list(obj.bins())
    if not bins or not all(b.hasSource("stat") for b in bins):
        return {}
    parts = [b.errDownUp("stat") for b in bins]
    return {"stat_lo": [_finite(abs(d)) for d, _ in parts], "stat_hi": [_finite(abs(u)) for _, u in parts]}


def _estimate(obj) -> tuple[list, ...]:
    lo, hi, y, err, down, up = [], [], [], [], [], []
    for b in obj.bins():
        d, u = b.totalErr()
        lo.append(b.xMin()), hi.append(b.xMax()), y.append(_finite(b.val()))
        err.append(_finite(0.5 * (abs(d) + abs(u)))), down.append(_finite(abs(d))), up.append(_finite(abs(u)))
    return lo, hi, y, err, down, up


def _histo(obj) -> tuple[list, ...]:
    lo, hi, y, err = [], [], [], []
    for b in obj.bins():
        lo.append(b.xMin()), hi.append(b.xMax()), y.append(b.sumW()), err.append(math.sqrt(abs(b.sumW2())))
    return lo, hi, y, err, err, err


def _scatter(obj) -> tuple[list, ...]:
    lo, hi, y, err, down, up = [], [], [], [], [], []
    for p in obj.points():
        xd, xu = p.xErrs()
        yd, yu = p.yErrs()
        lo.append(p.x() - abs(xd)), hi.append(p.x() + xu), y.append(p.y())
        err.append(0.5 * (abs(yd) + yu)), down.append(abs(yd)), up.append(yu)
    return lo, hi, y, err, down, up


def _discrete(obj, estimate: bool) -> tuple[list, ...]:
    """A discrete axis's bins, each its edge (a name or an integer), value, error and errors below and above."""
    edges, y, err, down, up = [], [], [], [], []
    for b in obj.bins():
        edges.append(b.xEdge())
        if estimate:
            d, u = b.totalErr()
            y.append(_finite(b.val())), err.append(_finite(0.5 * (abs(d) + abs(u))))
            down.append(_finite(abs(d))), up.append(_finite(abs(u)))
        else:
            e = math.sqrt(abs(b.sumW2()))
            y.append(b.sumW()), err.append(e), down.append(e), up.append(e)
    return edges, y, err, down, up


def series(reader: Reader, yoda_file, path: str, *, data: bool = False, raw: str | None = None, label: str = "") -> Series:
    """`path` of `yoda_file` as Paint loaded it; `raw`: the YODA path of its /RAW twin, whose entries void sparse bins."""
    obj = reader.get(yoda_file, path)
    kind = obj.type()
    discrete: dict = {}
    if kind in ("BinnedHisto<s>", "BinnedEstimate<s>", "BinnedHisto<i>", "BinnedEstimate<i>"):
        edges, y, err, down, up = _discrete(obj, kind.startswith("BinnedEstimate"))
        at = range(len(edges)) if kind.endswith("<s>") else [int(e) for e in edges]
        lo, hi = [n - 0.5 for n in at], [n + 0.5 for n in at]
        discrete = {"categories": edges} if kind.endswith("<s>") else {"integer": True}
    elif kind.startswith("Estimate1D") or kind == "BinnedEstimate1D":
        lo, hi, y, err, down, up = _estimate(obj)
        discrete = _stat(obj)
    elif kind.startswith("Histo1D"):
        lo, hi, y, err, down, up = _histo(obj)
        flows = obj.bins(True)                                      # round 32 C7: its under- and overflow
        discrete = {"flow_lo": flows[0].sumW(), "flow_hi": flows[-1].sumW()} if len(flows) >= 2 else {}
    elif kind.startswith("Scatter2D"):
        lo, hi, y, err, down, up = _scatter(obj)
    elif kind.startswith("Counter"):
        e = math.sqrt(abs(obj.sumW2()))
        lo, hi, y, err, down, up = [0.0], [1.0], [obj.sumW()], [e], [e], [e]
    elif kind.startswith("Estimate0D"):
        d, u = obj.totalErr()
        e = _finite(0.5 * (abs(d) + abs(u)))
        lo, hi, y, err, down, up = [0.0], [1.0], [_finite(obj.val())], [e], [e], [e]
    else:
        raise HeimdallError(f"{path} in {yoda_file} is a {kind}: no curve is drawn of it", where=str(yoda_file))
    entries: list = []
    if raw:
        twin = reader.get(yoda_file, raw)
        entries = [b.numEntries() for b in twin.bins()]
    return Series(lo=lo, hi=hi, y=y, err=err, err_lo=down, err_hi=up, raw=entries, label=label, data=data,
                  **discrete)


def as_arrays(s: Series) -> dict[str, np.ndarray]:
    """Its arrays by name, as the goldens' `loaded` holds them."""
    return {"lo": s.lo, "hi": s.hi, "y": s.y, "err": s.err, "raw": s.raw}
