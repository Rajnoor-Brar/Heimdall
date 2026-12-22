"""A page's numbers, in Paint's order (main.cc `one()`): what the drawing and the statistics read.

`numbers(page, reader)` takes a page whose document names YODA inputs (each `[[curve]]`'s `yoda`, `path` and `raw`, its
band members', `[data]`'s) and whose `style` is the merged style; it gives `PageNumbers`. `to_ranges_json` and
`to_stats_json` are Paint's `<page>.ranges.json` and `<page>.stats.json`, field for field.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field

from core.primitives.errors import HeimdallError

from painter.engine import legend as legends
from painter.engine import fit as fits_
from painter.engine import heat, load, ranges, transform
from painter.engine.ratio import difference_of, pull_of, ratio_of
from painter.engine.scales import scale_of, scaled
from painter.engine.series import Series
from painter.engine.stats import Statistics, statistics


PAD_KINDS = ("ratio", "difference", "pull")

#: curves.normalise's rules (round 32 C6): unit area; the data's area; the page's reference's (the data, else the
#: first curve); the first drawn bin at 1.
NORMALISE = ("area", "data", "reference", "first")


@dataclass(frozen=True)
class Pad:
    """One of a page's pads (round 30, [[plot.pads]]): its kind, what it is against ("data" or a curve's label), its
    curves' indices on the page and their series against it, the reference's own (1 ± its relative error on a ratio
    pad, 0 ± its error on a difference pad, none on a pull pad), and its range, height and y label as asked (None:
    the style's, the window found)."""
    kind: str
    against: str
    indices: tuple
    series: tuple
    own: Series | None = None
    range: tuple | None = None
    height: float | None = None
    label: str = ""


FIT_KEYS = ("curve", "model", "range", "draw", "show", "label", "start")


@dataclass(frozen=True)
class PageFit:
    """One of a page's [[plot.fits]] (round 31 P5e.2): its label, the curve it fits (its index on the page), the result
    (engine/fit.py's Fit), and how it is drawn ("line" or "band") and shown ("legend", "box" or "none")."""
    label: str
    curve: int
    fit: fits_.Fit
    draw: str = "line"
    show: str = "legend"

    def as_series(self, on: Series) -> Series:
        """The fit on `on`'s bins: its value at each bin's centre within the fit's range (NaN outside), its error the
        ±1σ band's half width. A pad's reference "fit:<label>"."""
        import numpy as np
        x = 0.5 * (on.lo + on.hi)
        inside = (x >= self.fit.range[0]) & (x <= self.fit.range[1])
        low, high = self.fit.band(x)
        y = np.where(inside, self.fit.at(x), math.nan)
        err = np.where(inside, 0.5 * (high - low), 0.0)
        return on.but(y=y, err=err, err_lo=err, err_hi=err, band_lo=[], band_hi=[], data=False, label=self.label,
                      stat_lo=[], stat_hi=[])


def _fits(specs: list, curves: list, warnings: list) -> tuple:
    """Each [[plot.fits]] entry fitted (round 31): its curve by label (the first when none is named), its model over its
    range (the curve's bins when none), started at `start`. An invalid fit is kept, said in a warning, and not drawn."""
    out, labels = [], [c.label for c in curves]
    for n, spec in enumerate(specs, start=1):
        name = spec.get("curve") or (labels[0] if labels else "")
        if name not in labels:
            raise HeimdallError(f"fit {n}: curve \"{name}\" is not on the page", hint=f"its curves: {', '.join(labels)}")
        model, given = str(spec.get("model", "")), spec.get("range")
        result = fits_.fit(curves[labels.index(name)], model, tuple(float(v) for v in given) if given else None,
                           spec.get("start"))
        label = str(spec.get("label") or f"{model} fit")
        if not result.valid:
            warnings.append(f"fit {n} ({label}): not valid, not drawn: {result.message}")
        out.append(PageFit(label, labels.index(name), result, spec.get("draw", "line"), spec.get("show", "legend")))
    return tuple(out)


def _pads(specs: list, curves: list, data: Series | None, warnings: list, fits: tuple = ()) -> tuple:
    """Each [[plot.pads]] entry's numbers (round 30): its reference found ("data", a curve by its label, or "fit:<label>",
    round 31: the fit on its curve's bins), its curves (by label; all but the reference when none are named), each
    against it by its kind. A pad against data on a page with none is left out, with a warning."""
    out = []
    labels = [c.label for c in curves]
    fitted = {f.label: f for f in fits}
    for n, spec in enumerate(specs, start=1):
        kind, against = spec.get("kind", "ratio"), str(spec.get("reference", "data"))
        if kind not in PAD_KINDS:
            raise HeimdallError(f"pad {n}: kind \"{kind}\" is not one of {', '.join(PAD_KINDS)}")
        if against.startswith("fit:"):
            if against[4:] not in fitted:
                raise HeimdallError(f"pad {n}: reference \"{against}\" is no fit of the page",
                                    hint=f"its fits: {', '.join(fitted) or 'none'} ([[plot.fits]] label)")
            one = fitted[against[4:]]
            reference, mine = one.as_series(curves[one.curve]), None
        elif against == "data":
            if data is None:
                warnings.append(f"pad {n}: the page has no data; not drawn")
                continue
            reference, mine = data, None
        elif against in labels:
            mine = labels.index(against)
            reference = curves[mine]
        else:
            raise HeimdallError(f"pad {n}: reference \"{against}\" is no curve of the page",
                                hint=f"\"data\", or a curve's label: {', '.join(labels)}")
        named = spec.get("curves") or []
        missing = [x for x in named if x not in labels]
        if missing:
            raise HeimdallError(f"pad {n}: curves {missing} are not on the page", hint=f"its curves: {', '.join(labels)}")
        indices = tuple(labels.index(x) for x in named) if named else tuple(i for i in range(len(curves)) if i != mine)
        made = {"ratio": ratio_of, "difference": difference_of, "pull": pull_of}[kind]
        own = None
        if kind == "ratio":
            own = ratio_of(reference, reference).but(data=reference.data)
        elif kind == "difference":
            own = difference_of(reference, reference).but(data=reference.data)
        given = spec.get("range")
        out.append(Pad(kind, against, indices, tuple(made(curves[i], reference) for i in indices), own,
                       tuple(float(v) for v in given) if given else None,
                       float(spec["height"]) if spec.get("height") else None, str(spec.get("label", ""))))
    return tuple(out)


def _factor(before: Series, after: Series) -> float | None:
    """The factor a normalisation scaled a curve by (round 35): its values after over before, on a bin both hold;
    None where no bin does."""
    for a, b in zip(after.y.tolist(), before.y.tolist()):
        if math.isfinite(a) and math.isfinite(b) and b != 0.0:
            return a / b
    return None


@dataclass(frozen=True)
class PageNumbers:
    """Everything a page's drawing and statistics take from its inputs. `curves`, `data` and `bands` are as drawn (voided,
    aligned, normalised, a band curve's envelope in its `band_lo`, `band_hi`); `x`, `y` the axes' ranges; `span` the
    statistics' x span (before the explicit ends, which only show); `legend` the place "auto" chose, "best" for
    matplotlib's own, "" for a place the style names; `ratios` each curve over the reference on its bins; `statistics`
    each curve's against the reference; `method`, each choice made, by name."""
    name: str
    curves: tuple = ()
    data: Series | None = None
    bands: tuple = ()
    x: ranges.Range = ranges.Range(0.0, 1.0)
    y: ranges.YRange = ranges.YRange(0.0, 1.0, 0.0)
    span: ranges.Range = ranges.Range(0.0, 1.0)
    largest: float = 0.0
    voided: tuple = ()
    data_bins: int = 0
    data_x: tuple = (0.0, 0.0)
    x_tool: bool = False
    y_tool: bool = False
    legend: str = ""
    ratios: tuple = ()
    statistics: tuple = ()
    warnings: tuple = ()
    method: dict = field(default_factory=dict)
    heatmap: bool = False
    logx: bool = False
    reference: str = "first"
    pads: tuple = ()
    fits: tuple = ()

    def to_ranges(self) -> dict:
        """ranges.json as a dict (what Page.ranges held from Paint)."""
        if self.heatmap:
            return {"heatmap": True}
        return json.loads(self.to_ranges_json())

    def to_ranges_json(self) -> str:
        """Paint's `rangesJson`: numbers at 10 digits (`%.10g`); a number that is not finite is null."""
        if self.heatmap:
            return '{"heatmap": true}'
        g = lambda v: "%.10g" % v if math.isfinite(v) else "null"
        voided = ", ".join(str(i + 1) for i in self.voided)
        return (f'{{"x": [{g(self.x.lo)}, {g(self.x.hi)}], "y": [{g(self.y.lo)}, {g(self.y.hi)}], "largest": {g(self.largest)}, '
                f'"voided": [{voided}], "data_bins": {self.data_bins}, "data_x": [{g(self.data_x[0])}, {g(self.data_x[1])}], '
                f'"x_tool": {str(self.x_tool).lower()}, "y_tool": {str(self.y_tool).lower()}, "legend": "{self.legend}"}}')

    def to_csv(self, ratio: bool = False) -> str:
        """The page's numbers as drawn (round 35 P7d.1, H6): `#` lines from the method record (normalise, voids, the
        statistics' span, the data's alignment, the x rule), then a row a bin and curve, the data first: its label,
        lo, hi, value, err_lo, err_hi, and with `ratio` (a ratio pad drawn) the curve over the reference on that bin,
        with its errors. Every number at 10 digits; one not finite is empty. Never recomputed: what the page drew."""
        g = lambda v: "%.10g" % v if isinstance(v, (int, float)) and math.isfinite(v) else ""
        m = self.method
        lines = [f"# page: {self.name}",
                 f"# normalise: {m.get('normalise', False)}",
                 f"# void: {json.dumps(m.get('void', {}), sort_keys=True)}",
                 f"# span: {g(self.span.lo)}, {g(self.span.hi)} (the statistics' x span)",
                 f"# align: {m.get('align', 'no data')}",
                 f"# x: {json.dumps(m.get('x', {}), sort_keys=True)}"]
        head = ["curve", "lo", "hi", "value", "err_lo", "err_hi"] + (["ratio", "ratio_err_lo", "ratio_err_hi"] if ratio else [])
        lines.append(",".join(head))

        def quoted(text: str) -> str:
            return '"' + text.replace('"', '""') + '"' if any(c in text for c in ',"\n') else text
        drawn = ([(self.data, None)] if self.data is not None else []) + [
            (c, self.ratios[i] if i < len(self.ratios) else None) for i, c in enumerate(self.curves)]
        for series, over in drawn:
            on = {(float(lo), float(hi)): j for j, (lo, hi) in enumerate(zip(over.lo, over.hi))} if over is not None else {}
            for j in range(len(series.y)):
                row = [quoted(series.label or ("data" if series.data else "")), g(float(series.lo[j])), g(float(series.hi[j])),
                       g(float(series.y[j])), g(float(series.err_lo[j])), g(float(series.err_hi[j]))]
                if ratio:
                    k = on.get((float(series.lo[j]), float(series.hi[j])))
                    row += [g(float(over.y[k])), g(float(over.err_lo[k])), g(float(over.err_hi[k]))] if k is not None else ["", "", ""]
                lines.append(",".join(row))
        return "\n".join(lines) + "\n"

    def to_stats_json(self) -> str:
        """Paint's `statisticsJson`: areas and χ² at 10 digits, the measured bins whole (`%.17g`), null for NaN."""
        number = lambda v: "%.10g" % v if math.isfinite(v) else "null"
        exact = lambda v: "%.17g" % v if math.isfinite(v) else "null"
        rows = []
        for c, s in enumerate(self.statistics):
            measured = ", ".join("[" + ", ".join(exact(v) for v in row) + "]" for row in s.measured)
            own = self.reference == "first" and c == 0
            rows.append(f'{{"bins": {s.bins}, "area": {number(s.area)}, "area_err": {number(s.area_err)}, '
                        f'"ref_area": {number(s.ref_area)}, "cmp_area": {number(s.cmp_area)}, "ratio_area": {number(s.ratio_area)}, '
                        f'"ratio_sum": {number(s.ratio_sum)}, "ratio_width": {number(s.ratio_width)}, '
                        f'"abs_area": {number(s.abs_area)}, "compared": {s.compared}, "chi2": {number(s.chi2)}, '
                        f'"ndf": {s.ndf}, "measured": [{measured}], "reference": {str(own).lower()}}}')
        return (f'{{"page": {json.dumps(self.name)}, "reference": "{self.reference}", '
                f'"x": [{number(self.span.lo)}, {number(self.span.hi)}], "curves": [{", ".join(rows)}]}}')

    def to_ratio(self) -> dict:
        """What `Paint.exe --dump-ratio` gave: each curve's ratio values and errors, None for a void bin."""
        value = lambda v: v if math.isfinite(v) else None
        return {"ratio": [[value(v) for v in r.y.tolist()] for r in self.ratios],
                "error": [[value(e) if math.isfinite(v) else None for v, e in zip(r.y.tolist(), r.err.tolist())]
                          for r in self.ratios]}


def _gutter(settings: dict, key: str) -> float | None:
    value = settings.get(key)
    if value is None or value == "default":
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise HeimdallError(f'[page].{key} must be a number >= 0 or "default"')
    return float(value)


def _ends(settings: dict, key: str) -> tuple[float | None, float | None]:
    value = settings.get(key)
    if value is None:
        return None, None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise HeimdallError(f"[page].{key} must be [minimum, maximum]")
    out = []
    for v in value:
        if v == "default":
            out.append(None)
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            out.append(float(v))
        else:
            raise HeimdallError(f'[page].{key} entries must be finite numbers or "default"')
    return out[0], out[1]


CATEGORIES_LINEAR = "the .plot asks a log x of a categorical axis; drawn linear"


def _categorical(settings: dict, x_scale: str) -> bool:
    """A categorical x axis's refusals (round 27): its places are bin numbers, so no log x (asked by axes.x.scale), x
    range or x gutter. True: the .plot's own LogX, which is dropped (CATEGORIES_LINEAR)."""
    if x_scale not in ("auto", "linear"):
        raise HeimdallError(f"a categorical x axis is drawn linear; axes.x.scale asks {x_scale}",
                            hint='set [plot.axes.x] scale = "auto" or "linear"')
    if _ends(settings, "x_range") != (None, None):
        raise HeimdallError("axes.x.range is refused on a categorical x axis: its places are bin numbers")
    if _gutter(settings, "x_gutter") is not None:
        raise HeimdallError("axes.x.gutter is refused on a categorical x axis: its places are bin numbers")
    return x_scale == "auto" and bool(settings.get("logx"))


def _style(style: dict, *keys, default=None):
    for key in keys:
        if not isinstance(style, dict) or key not in style:
            return default
        style = style[key]
    return style


def numbers(page, reader: load.Reader | None = None) -> PageNumbers:
    """The page's numbers, in Paint's order. Refused, as Paint refuses the page: explicit ends that leave no increasing
    range (or a lower end ≤ 0 on a log axis)."""
    reader = reader or load.Reader()
    document, style = page.document, getattr(page, "style", None) or {}
    settings = document.get("page", {})
    name = settings.get("name", getattr(page, "name", "page"))
    if settings.get("heatmap"):
        c = document["curve"][0]
        xs, ys = heat.edges(reader, c["yoda"], c["path"])
        x_ends, y_ends = _ends(settings, "x_range"), _ends(settings, "y_range")
        why = heat.refusal(xs, ys, x_ends, y_ends, bool(settings.get("logx")), bool(settings.get("logy")))
        if why:
            raise HeimdallError(why)
        whole = bool(_style(style, "heat", "whole_bins", default=True))
        x, y = heat.span(xs, *x_ends, whole=whole), heat.span(ys, *y_ends, whole=whole)
        return PageNumbers(name, x=ranges.Range(*x), y=ranges.YRange(*y, 0.0), heatmap=True,
                           method={"heatmap": True, "whole_bins": whole, "x": {"ends": list(x_ends), "shown": list(x)},
                                   "y": {"ends": list(y_ends), "shown": list(y)}})
    linear = float(_style(style, "axes", "symlog_linear", default=1.0))
    sx = scale_of(_style(style, "axes", "x", "scale", default="auto"), bool(settings.get("logx")), linear)
    sy = scale_of(_style(style, "axes", "y", "scale", default="auto"), bool(settings.get("logy")), linear)
    logx, logy = sx.kind == "log", sy.kind == "log"
    method: dict = {"order": "load, void, align, normalise, envelope, x range, span, x ends, logit x, y range, y ends, "
                             "logit y, legend, statistics, ratio"}
    warnings: list[str] = []

    entries = document.get("curve", [])
    curves = [load.series(reader, c["yoda"], c["path"], raw=c.get("raw"), label=c.get("label", "")) for c in entries]
    members = [[load.series(reader, m["yoda"], m["path"]) for m in c.get("band", [])] for c in entries]
    data = None
    if document.get("data"):
        d = document["data"]
        data = load.series(reader, d["yoda"], d["path"], data=True, label=d.get("label", ""))

    names = settings.get("categories") or []
    if names:                                          # axes.x.categories: a numeric object's bins named (round 27)
        curves = [transform.named(c, names) for c in curves]
        members = [[transform.named(m, names) for m in band] for band in members]
        data = transform.named(data, names) if data is not None else None
    if any(c.categories for c in curves):
        if _categorical(settings, _style(style, "axes", "x", "scale", default="auto")):
            warnings.append(CATEGORIES_LINEAR)
        sx, logx = scale_of("linear", False, linear), False
    method["categories"] = list(curves[0].categories) if curves and curves[0].categories else []

    void_empty, min_entries = bool(settings.get("void_empty")), int(settings.get("min_entries", 0))
    mask = transform.void_mask(curves, void_empty, min_entries)
    if (void_empty or min_entries > 0) and not mask and len(curves) > 1:
        warnings.append(transform.DIFFERENT_BINNINGS)
    curves = transform.apply_void(curves, mask)
    members = [transform.apply_void(band, mask) for band in members]
    method["void"] = {"void_empty": void_empty, "min_entries": min_entries,
                      "voided": [i + 1 for i, v in enumerate(mask) if v], "shared_binning": bool(mask) or len(curves) < 2}

    if data is not None:
        by_name = bool(data.categories) and bool(curves[0].categories)
        aligned = transform.align_by_name(data, curves[0]) if by_name else transform.align_to(data, curves[0])
        method["align"] = "kept" if aligned is not None and len(aligned) == len(data) else \
            "trimmed" if aligned is not None else "dropped"
        if aligned is None:
            warnings.append(transform.DATA_DROPPED)
        data = aligned

    before = list(curves)                              # round 35: each curve's factor, where a rule scales it
    rule = settings.get("normalise")                   # round 32 C6: one rule a name
    if rule not in (None, False) + NORMALISE:
        raise HeimdallError(f'[page].normalise must be false or one of {", ".join(NORMALISE)}')
    if rule == "data" and data is None:
        raise HeimdallError(f'curves.normalise "data" on {name}: the page has no data',
                            hint='"area", "reference" (its first curve), "first", or data for this page')
    if rule == "area":
        curves = [transform.normalise(c) for c in curves]
        members = [[transform.normalise(m) for m in band] for band in members]
        data = transform.normalise(data) if data is not None else None
    elif rule in ("data", "reference") and curves:
        reference = data if data is not None else curves[0]
        curves = [transform.to_area_of(c, reference) for c in curves]
        members = [[transform.to_area_of(m, reference) for m in band] for band in members]
    elif rule == "first":
        curves = [transform.first_at_one(c) for c in curves]
        members = [[transform.first_at_one(m) for m in band] for band in members]
        data = transform.first_at_one(data) if data is not None else None
    method["normalise"] = rule or False
    if rule:                                           # only where scaled: a page without a rule keeps its method
        method["factors"] = [_factor(b, c) for b, c in zip(before, curves)]

    banded = []
    for c, band in enumerate(members):
        if band:
            made = transform.envelope(curves[c], band)
            if made is None:
                warnings.append(transform.NO_BAND)
            else:
                curves[c] = made
                banded.append(c)
    method["bands"] = banded

    stacked = bool(_style(style, "curves", "stack", default=False))
    if stacked and len(curves) > 1:                    # curves.stack (round 28 P5b.3): each the sum of those up to it
        if banded:
            raise HeimdallError("curves.stack is refused with a band: a stack sums curves, a band is their spread")
        if not all(transform.same_binning(curves[0], c) for c in curves[1:]):
            raise HeimdallError("curves.stack needs the curves on one binning; they differ")
        curves = transform.stacked(curves)
    method["stack"] = stacked
    method["errors"] = {"drawn": "below and above, each as the input has it", "measured": "their mean (Q20)"}

    every = list(curves) + [m for c in banded for m in members[c]] + ([data] if data is not None else [])
    auto_range, pad = bool(settings.get("auto_range")), int(settings.get("range_pad", 0))
    x = ranges.auto(every, pad) if auto_range else ranges.full(every)
    if not math.isfinite(x.lo) or not math.isfinite(x.hi):
        x = ranges.full(every)
    x_gutter = _gutter(settings, "x_gutter")
    x = ranges.x_with_gutter(x, x_gutter, logx)
    span = x
    x_ends = _ends(settings, "x_range")
    lo, hi, ok = ranges.limited(x.lo, x.hi, *x_ends, logx)
    if not ok:
        raise HeimdallError("[page].x_range must leave an increasing range (positive on log x)")
    x = ranges.Range(lo, hi)
    if sx.kind == "logit":
        x = ranges.inside_logit(x, every, False)
    y_gutter = _gutter(settings, "y_gutter")
    y = ranges.y_range(every, x, y_gutter, logy)
    y_ends = _ends(settings, "y_range")
    lo, hi, ok = ranges.limited(y.lo, y.hi, *y_ends, logy)
    if not ok:
        raise HeimdallError("[page].y_range must leave an increasing range (positive on log y)")
    y = ranges.YRange(lo, hi, y.largest, y.tool)
    if sy.kind == "logit":
        inside = ranges.inside_logit(ranges.Range(y.lo, y.hi), every, True)
        y = ranges.YRange(inside.lo, inside.hi, y.largest, y.tool)
    method["x"] = {"rule": "auto_range" if auto_range else "full", "range_pad": pad, "gutter": x_gutter,
                   "ends": list(x_ends), "scale": sx.kind}
    method["y"] = {"rule": "ROOT's choice" if y.tool else "gutter", "gutter": y_gutter, "ends": list(y_ends), "scale": sy.kind}

    corner = _style(style, "legend", "position", default="auto")
    where = ""
    if corner == "auto" and (curves or data is not None):
        seen = scaled(data if data is not None else curves[0], sx, sy)
        dx, dy = ranges.Range(sx.to(x.lo), sx.to(x.hi)), ranges.Range(sy.to(y.lo), sy.to(y.hi))
        where = legends.auto(seen, dx, dy, logx, logy)
    elif corner == "best":
        where = "best"
    method["legend"] = {"position": corner if isinstance(corner, str) else list(corner), "placed": where}

    reference = data if data is not None else (curves[0] if curves else None)
    ratios = tuple(ratio_of(c, reference) for c in curves) if reference is not None else ()
    numbers_ = tuple(statistics(c, reference, span.lo, span.hi, logx) for c in curves) if reference is not None else ()
    fits = _fits(settings.get("fits") or [], curves, warnings)
    if fits:                                           # only where asked, as pads
        method["fits"] = [{"label": f.label, "curve": f.curve + 1, "model": f.fit.model, "range": list(f.fit.range),
                           "valid": f.fit.valid} for f in fits]
    pads = _pads(settings.get("pads") or [], curves, data, warnings, fits)
    if pads:                                           # only where asked: a page without pads keeps its method
        method["pads"] = [{"kind": p.kind, "against": p.against, "curves": [i + 1 for i in p.indices]} for p in pads]
    x_tool = x_ends == (None, None) and x_gutter is None and not auto_range and sx.kind != "logit"
    y_tool = y_ends == (None, None) and y.tool and sy.kind != "logit"
    return PageNumbers(name, tuple(curves), data, tuple(tuple(m) for m in members), x, y, span, y.largest,
                       tuple(i for i, v in enumerate(mask) if v), len(data) if data is not None else 0,
                       (float(data.lo[0]), float(data.hi[-1])) if data is not None else (0.0, 0.0), x_tool, y_tool,
                       where, ratios, numbers_, tuple(warnings), method, False, logx,
                       "data" if data is not None else "first", pads, fits)


def statistics_of(numbers_: PageNumbers) -> list[Statistics]:
    return list(numbers_.statistics)
