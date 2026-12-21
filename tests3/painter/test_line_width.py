"""curves.width is points in mpl's PDFs (round 08 P2.2; round 24: mpl alone): the `w` operator a curve's path is
stroked with, read from each PDF's content streams (zlib, no PDF library), is the key's width within 5 %."""

from __future__ import annotations

import re
import zlib
from pathlib import Path

import pytest

from test_style_read import draw_pdf, sources  # noqa: F401  (the fixture)

pytestmark = [pytest.mark.slow, pytest.mark.filterwarnings("ignore::DeprecationWarning")]

STROKE = re.compile(rb"([0-9.]+) w\b")


def streams(pdf: Path) -> bytes:
    """Every content stream of a PDF, inflated where it is Flate-compressed."""
    raw, out = pdf.read_bytes(), b""
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        body = match.group(1)
        try:
            out += zlib.decompress(body) + b"\n"
        except zlib.error:
            out += body + b"\n"
    return out


def widths(pdf: Path) -> set[float]:
    """The stroke widths a PDF draws, in points: each `w` operand times the scale of a `cm` set before the first
    stroke (matplotlib draws in points, under none)."""
    body = streams(pdf)
    first = STROKE.search(body)
    scale = 1.0
    if first:
        before = re.findall(rb"([-0-9.]+) 0 0 ([-0-9.]+) [-0-9.]+ [-0-9.]+ cm", body[:first.start()])
        scale = float(before[-1][0]) if before else 1.0
    return {round(float(w) * scale, 3) for w in STROKE.findall(body)}


@pytest.mark.parametrize("dpi", [50, 300])
def test_a_curves_width_is_its_points(sources, dpi):  # noqa: F811  (imported pytest fixture)
    """At curves.width = 1 and 3 the PDF strokes with that width (to 5 %), whatever the PNG's dpi: the widths the
    3 pt page has and the 1 pt page lacks are all 3 pt, and the 1 pt page has a 1 pt stroke."""
    one, three = (widths(draw_pdf(sources, {"curves.width": w, "output.dpi": dpi}, f"{dpi}_w{w}")) for w in (1.0, 3.0))
    new = three - one
    assert new, f"no stroke width moved with curves.width ({sorted(one)} → {sorted(three)})"
    assert all(abs(w - 3.0) <= 0.15 for w in new), f"curves.width = 3 strokes {sorted(new)}"
    assert any(abs(w - 1.0) <= 0.05 for w in one), f"curves.width = 1 strokes none of {sorted(one)}"


def test_the_frame_is_axes_frame_width(sources):  # noqa: F811  (imported pytest fixture)
    """axes.frame_width (0.6 by default) strokes the frame and its ticks: the PDF has it, and 1.5 moves it to 1.5."""
    thin, thick = (widths(draw_pdf(sources, {"axes.frame_width": w}, f"frame{w}")) for w in (0.6, 1.5))
    assert any(abs(w - 0.6) <= 0.03 for w in thin), f"no 0.6 pt stroke in {sorted(thin)}"
    assert any(abs(w - 1.5) <= 0.075 for w in thick - thin), f"no 1.5 pt stroke in {sorted(thick)}"
