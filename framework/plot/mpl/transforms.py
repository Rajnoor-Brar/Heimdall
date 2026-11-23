"""framework/plot/mpl/transforms.py — what the mpl backend does to YODA objects and settings before it draws.

doc:plot-backends. The page's curves get their voided bins, their unit area and their band envelopes; the
reference is cut to the bins Paint aligned; the ratio pad gets Paint's window; the axes get Paint's ranges
(`axis_limits`); `validate` is what matplotlib cannot draw (a colour it has no name for). Loaded by backend.py
by path (backends are plugins), so it imports only what a plugin may.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from runner.errors import HeimdallError
from runner.hepfiles import base_path

_HEX = re.compile(r"#[0-9A-Fa-f]{6}")
_NAMED = ("kWhite", "kBlack", "kGray", "kRed", "kGreen", "kBlue", "kYellow", "kMagenta", "kCyan")   # backend._ROOT_COLOURS


def validate(settings: dict, beside_root: bool = False, curve_styles: list[dict] = ()) -> None:
    """The colours matplotlib draws (V67): #rrggbb, and for a style's palette and data colour also a bare ROOT name
    (kBlack). Every style key and [plot].root_style are read as Paint reads them (round 08 P1.3)."""
    hint = 'write it as "#rrggbb", which both backends draw'
    for look in curve_styles:
        for key in ("colour", "fill_colour"):
            value = look.get(key)
            if value is not None and value != "default" and not _HEX.fullmatch(str(value)):
                raise HeimdallError(f"the mpl backend cannot draw the curve {key.replace('_', ' ')} {value!r}",
                                    where="[quantities].styles", hint=hint)
    layers = [("[plot.style]", settings.get("style", {}))] + [
        (f"[plot.figures.{key}].style", table.get("style", {})) for key, table in settings.get("figures", {}).items()
        if isinstance(table, dict)]
    for where, layer in layers:
        palette = layer.get("curves", {}).get("palette", "default")
        named = [("curves.palette", v) for v in (palette if isinstance(palette, list) else [])]
        if layer.get("data", {}).get("colour", "default") != "default":
            named.append(("data.colour", layer["data"]["colour"]))
        for key, value in named:
            if not (_HEX.fullmatch(str(value)) or value in _NAMED):
                raise HeimdallError(f'{where} {key} {value!r} cannot be drawn by backend = "mpl"', where=where, hint=hint)


def _void(estimate, voided: list, source: Path) -> bool:
    if "Estimate" not in estimate.type():
        raise HeimdallError(f"cannot void bins of {estimate.path()}, a {estimate.type()}", where=str(source))
    for index in voided:
        estimate.bin(index).setVal(float("nan"))
        estimate.bin(index).rmErrs()
    return True


def _envelope(estimate, members: list) -> bool:
    """V69: a band curve's errors become its members' min–max envelope around it, which mkhtml draws as
    the curve's error band (ErrorBand=1), as Paint draws its envelope."""
    for i in range(1, estimate.numBins() + 1):
        b = estimate.bin(i)
        values = [b.val()] + [m.bin(i).val() for m in members]
        b.rmErrs()
        if all(math.isfinite(v) for v in values):
            b.setErr((min(values) - b.val(), max(values) - b.val()))
    return True


def _normalise(estimate) -> bool:
    """V68: unit area, Σ value·width over the finite bins (Paint's normalise); every error scaled with it."""
    bins = [estimate.bin(i) for i in range(1, estimate.numBins() + 1)]
    area = sum(b.val() * (b.xMax() - b.xMin()) for b in bins if math.isfinite(b.val()))
    if not (area > 0 and math.isfinite(area)):
        return False
    for b in bins:
        errors = {name: b.errDownUp(name) for name in b.sources()}
        b.setVal(b.val() / area)
        for name, (down, up) in errors.items():
            b.setErr((down / area, up / area), name)
    return True


def _reference(yoda, page):
    """The mapped reference object, cut to the run of bins Paint aligned to the MC edges (mkhtml's
    ratio needs every reference edge to be an MC edge), renamed /REF/<analysis>/<object>."""
    source = yoda.read(str(page.data[0]))[page.data[1]]
    lo, hi = page.ranges["data_x"]
    keep = [i for i in range(1, source.numBins() + 1)
            if source.bin(i).xMin() >= lo - 1e-9 * abs(lo) and source.bin(i).xMax() <= hi + 1e-9 * abs(hi)]
    edges = [source.bin(i).xMin() for i in keep] + [source.bin(keep[-1]).xMax()]
    out = yoda.BinnedEstimate1D(edges, "/REF" + base_path(page.object))
    for k, i in enumerate(keep, start=1):
        out.bin(k).setVal(source.bin(i).val())
        for name in source.bin(i).sources():
            out.bin(k).setErr(source.bin(i).errDownUp(name), name)
    if page.document["page"].get("normalise") == "area":
        _normalise(out)
    return out


def _bins(obj) -> list[tuple[float, float, float, float]]:
    """(x low, x high, value, error) per bin of a histogram (as drawn: per unit x) or an estimate."""
    estimate = obj.mkEstimate() if hasattr(obj, "mkEstimate") else obj
    out = []
    for i in range(1, estimate.numBins() + 1):
        b = estimate.bin(i)
        try:
            error = b.totalErrAvg()
        except Exception:                        # an estimate with no error source
            error = 0.0
        out.append((b.xMin(), b.xMax(), b.val(), error))
    return out


def ratio_window(curves: list, reference, x: tuple, ratio_style: dict) -> tuple[float, float]:
    """Paint's rule for the ratio pad (Draw.hh ratioRange), so both backends show the same window:
    at least `range`, widened to every ratio drawn (0.9 × (r − err), 1.1 × (r + err)) on bins in the
    x range, never past `limits` (V48). `curves` and `reference` are lists of `_bins`."""
    lo, hi = ratio_style["range"]
    by_edges = {(round(a, 9), round(b, 9)): (v, e) for a, b, v, e in reference}
    for curve in curves:
        for a, b, value, error in curve:
            ref = by_edges.get((round(a, 9), round(b, 9)))
            if ref is None or not ref[0] or not (b > x[0] and a < x[1]):
                continue
            r, err = value / ref[0], error / abs(ref[0])
            if math.isfinite(r):
                lo, hi = min(lo, 0.9 * (r - err)), max(hi, 1.1 * (r + err))
    limits = ratio_style["limits"]
    return max(lo, limits[0]), min(hi, limits[1])


def axis_limits(page) -> tuple[tuple, tuple]:
    """The axes' ranges Paint drew (its --dump-ranges): ((x low, x high), (y low, y high)), an axis (None, None)
    where the page leaves it to the tool (no gutter, `x_tool`/`y_tool`), as ROOT chooses it for Paint."""
    out = []
    for axis in ("x", "y"):
        lo, hi = page.ranges[axis]
        given = not page.ranges.get(f"{axis}_tool") and all(isinstance(v, (int, float)) and math.isfinite(v) for v in (lo, hi))
        out.append((float(lo), float(hi)) if given else (None, None))
    return out[0], out[1]


def _step(width: float) -> float:
    """The smallest 1, 2 or 5 × 10^k at least `width`: ROOT's choice for at most n divisions."""
    power = 10.0 ** math.floor(math.log10(width))
    return next(m * power for m in (1, 2, 5, 10) if m * power >= width * (1 - 1e-9))
