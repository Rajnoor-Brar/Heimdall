"""The working layer (round 35 P7d.2, F5): a page's figure annotated with what the engine did to its numbers, drawn
into its own file, <page>.working.<fmt>, so the page itself is never the annotated one. All of it from
`PageNumbers.method` and the numbers the page drew: the voided bins hatched, the x gutters shaded, the statistics'
span bracketed, and a box naming the data's alignment, the normalisation and each curve's factor."""

from __future__ import annotations

import math

from core.primitives.palettes import load as load_palettes

HATCH = "////"
SHADE, SPAN, BOX = (load_palettes().working[k] for k in ("shade", "span", "box"))     # palettes.toml's [working]


def _void(ax, numbers) -> list:
    """Each voided bin hatched across the frame (its edges the first curve's)."""
    if not numbers.voided or not numbers.curves:
        return []
    first = numbers.curves[0]
    return [ax.axvspan(float(first.lo[i]), float(first.hi[i]), facecolor="none", edgecolor=SHADE, hatch=HATCH,
                       linewidth=0.0, zorder=0.5, label="voided") for i in numbers.voided if i < len(first.lo)]


def _gutters(ax, numbers) -> list:
    """The x gutters: the frame beyond the curves' own bins, shaded, where `method["x"]["gutter"]` widened it."""
    if numbers.method.get("x", {}).get("gutter") is None or not numbers.curves:
        return []
    lo = min(float(c.lo.min()) for c in numbers.curves)
    hi = max(float(c.hi.max()) for c in numbers.curves)
    out = []
    for a, b in ((numbers.x.lo, lo), (hi, numbers.x.hi)):
        if math.isfinite(a) and math.isfinite(b) and b > a:
            out.append(ax.axvspan(a, b, color=SHADE, alpha=0.2, linewidth=0.0, zorder=0.4, label="gutter"))
    return out


def _span(ax, numbers) -> list:
    """The statistics' x span: a dashed line at each end and a bracket over the frame's top between them."""
    lo, hi = numbers.span.lo, numbers.span.hi
    if not (math.isfinite(lo) and math.isfinite(hi)):
        return []
    lines = [ax.axvline(v, color=SPAN, linestyle="--", linewidth=0.8, zorder=6, label="span") for v in (lo, hi)]
    ax.annotate("", xy=(lo, 1.0), xytext=(hi, 1.0), xycoords=("data", "axes fraction"),
                textcoords=("data", "axes fraction"), arrowprops={"arrowstyle": "|-|", "color": SPAN, "linewidth": 0.8},
                annotation_clip=False)
    return lines


def lines_of(numbers) -> list[str]:
    """The box's lines: the data's alignment, the normalisation and each curve's factor, the voided bins, the span."""
    m = numbers.method
    g = lambda v: "%.4g" % v if isinstance(v, (int, float)) and math.isfinite(v) else "–"
    out = [f"data: {m.get('align', 'none')}" + (f", {numbers.data_bins} bins" if numbers.data is not None else "")]
    rule = m.get("normalise", False)
    out.append(f"normalise: {rule or 'none'}")
    for curve, factor in zip(numbers.curves, m.get("factors") or ()):
        out.append(f"  {curve.label or 'curve'}: × {g(factor)}")
    voided = m.get("void", {}).get("voided") or []
    out.append(f"voided: {len(numbers.voided)} bin(s)" + (f" (bin {', '.join(map(str, voided))}, from 1)" if voided else ""))
    out.append(f"span: {g(numbers.span.lo)} to {g(numbers.span.hi)}")
    return out


def annotate(ax, numbers, size: float = 7.0):
    """The page's main frame annotated (its figure is the working file's own): the marks, then the box at the frame's
    lower left. The box's text artist."""
    _void(ax, numbers)
    _gutters(ax, numbers)
    _span(ax, numbers)
    return ax.text(0.02, 0.02, "\n".join(lines_of(numbers)), transform=ax.transAxes, ha="left", va="bottom",
                   fontsize=size, family="monospace", zorder=10,
                   bbox={"boxstyle": "round,pad=0.4", "facecolor": BOX, "edgecolor": SHADE, "linewidth": 0.6})
