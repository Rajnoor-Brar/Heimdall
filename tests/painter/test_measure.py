"""plot/engine/measure.py (round 42 P1.2, S-2): a curve measured against its reference through a lens, with no page.
A lens equal to a page's gives the page's measured bins exactly; a curve's numbers do not depend on its page-mates
(C2); a stack cannot reach a measurement (C5); `rebin` and what it leaves out."""

from __future__ import annotations

import ast
import math
from pathlib import Path

import numpy as np
import pytest

from paint_goldens import REPO, answers, page_of, same
from painter.engine import load, measure as engine_measure, page, ranges, transform
from painter.engine.series import Series
from painter.engine.stats import statistics
from stats.lens import Lens


def series(edges, y, err=None, data=False):
    err = err if err is not None else [0.1 * abs(v) + 0.01 for v in y]
    return Series(lo=edges[:-1], hi=edges[1:], y=y, err=err, err_lo=err, err_hi=err, data=data)


def lens_of(settings: dict, window) -> Lens:
    return Lens(normalise=settings.get("normalise") or False, window=window, void_empty=bool(settings.get("void_empty")),
                min_entries=int(settings.get("min_entries", 0)), logx=bool(settings.get("logx")))


def _alone(golden: dict) -> bool:
    """A page each of whose curves a lens can measure as the page does: no band, no stack, no categories, one
    binning, and no void asked unless it holds one curve (a page voids a bin over every curve it holds)."""
    doc, yo = golden["document"]["page"], golden["yoda"]
    if any(c.get("band") for c in yo["curves"]) or (golden.get("style") or {}).get("curves", {}).get("stack"):
        return False
    if doc.get("categories") or ((doc.get("void_empty") or doc.get("min_entries")) and len(yo["curves"]) > 1):
        return False
    return "error" not in (golden["ranges"] or {}) and not (golden["ranges"] or {}).get("heatmap")


PAGES = {n: g for n, g in answers().items() if _alone(g)}


@pytest.mark.parametrize("name", sorted(PAGES))
def test_a_lens_equal_to_a_pages_gives_its_measured_bins_exactly(name):
    """The page's span given as the window, its keys as the lens: every curve's measured bins and totals, to the bit."""
    golden = PAGES[name]
    drawn = page_of(golden)
    numbers = page.numbers(drawn, load.Reader())
    if not numbers.statistics or len({len(c) for c in numbers.curves}) > 1:
        pytest.skip("no reference, or curves on several binnings")
    reader = load.Reader()
    doc = drawn.document
    curves = [load.series(reader, c["yoda"], c["path"], raw=c.get("raw"), label=c.get("label", "")) for c in doc["curve"]]
    data = load.series(reader, doc["data"]["yoda"], doc["data"]["path"], data=True) if doc.get("data") else None
    lens = lens_of(doc["page"], (numbers.span.lo, numbers.span.hi))
    if lens.logx != numbers.logx:
        lens = Lens(**{**lens.__dict__, "logx": numbers.logx})
    if data is not None and transform.align_to(data, curves[0]) is None:
        pytest.skip("the page drops its data")
    reference = data if data is not None else _as_page_has_it(curves[0], doc["page"])
    for i, (curve, want) in enumerate(zip(curves, numbers.statistics)):
        got = engine_measure.measure(curve, reference, lens)
        assert got.measured == want.measured, (name, i)
        assert (got.bins, got.area, got.chi2, got.ndf, got.abs_area, got.ratio_area) == \
               (want.bins, want.area, want.chi2, want.ndf, want.abs_area, want.ratio_area), (name, i)


def _as_page_has_it(first: Series, settings: dict) -> Series:
    """The first curve as a point reference: measure voids and normalises it itself, as the page does its first curve."""
    return first


def test_c2_a_curves_numbers_do_not_depend_on_its_page_mates():
    """C2's closer: A beside a wide mate and beside a narrow one is measured on two spans by a page, and on one by a
    lens: the same bytes both times."""
    edges = list(np.arange(0.0, 11.0))
    a = series(edges, [0, 0, 1, 2, 3, 2, 1, 0, 0, 0])
    wide = series(edges, [1] * 10)
    narrow = series(edges, [0, 0, 0, 1, 1, 1, 0, 0, 0, 0])
    data = series(edges, [0.5, 0.5, 1, 2, 3, 2, 1, 0.5, 0.5, 0.5], data=True)
    span = lambda mate: ranges.auto([a, mate, data], 0)
    beside_wide, beside_narrow = (statistics(a, data, span(m).lo, span(m).hi) for m in (wide, narrow))
    assert beside_wide.measured != beside_narrow.measured or span(wide) == span(narrow)
    lens = Lens(window="reference")
    first, second = (repr(engine_measure.measure(a, data, lens)) for _ in (wide, narrow))
    assert first == second


def test_c5_a_lens_has_no_stack_and_plots_stack_moves_no_lens():
    with pytest.raises(Exception, match="no key 'stack'"):
        Lens.of({"lens": "s", "lenses": {"s": {"stack": True}}}, {})
    plain = Lens.of({}, {"curves": {"normalise": "area"}})
    assert Lens.of({}, {"curves": {"normalise": "area", "stack": True}}).key == plain.key


def test_nested_rebin_compares_a_finer_reference_and_counts_what_no_rule_covers():
    curve = series([0.0, 2.0, 4.0, 6.0], [1.0, 2.0, 3.0])
    finer = series([0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0], [1.0, 1.0, 2.0, 2.0, 3.0, 3.0], data=True)
    exact = engine_measure.measure(curve, finer, Lens(window="full"))
    nested = engine_measure.measure(curve, finer, Lens(window="full", rebin="nested"))
    assert exact.compared == 0 and exact.left_out == 6
    assert nested.compared == 3 and nested.left_out == 0 and nested.abs_area == 0.0
    shifted = series([0.5, 1.5, 2.5], [1.0, 2.0], data=True)
    odd = engine_measure.measure(curve, shifted, Lens(window="full", rebin="nested"))
    assert odd.compared == 0 and odd.left_out == 2


def test_a_coarser_reference_is_compared_by_the_exact_rule_as_today():
    curve = series([0.0, 1.0, 2.0, 3.0, 4.0], [1.0, 1.0, 2.0, 2.0])
    coarse = series([0.0, 2.0, 4.0], [1.0, 2.0], data=True)
    got = engine_measure.measure(curve, coarse, Lens(window="full"))
    assert got.compared == 2 and got.left_out == 0 and got.measured == statistics(curve, coarse, 0, 4).measured


def test_no_reference_gives_the_curves_own_area():
    curve = series([0.0, 1.0, 2.0], [1.0, 3.0])
    got = engine_measure.measure(curve, None, Lens(window="full"))
    assert got.bins == 2 and got.area == 4.0 and got.compared == 0


def test_the_measure_never_imports_the_page():
    tree = ast.parse((REPO / "framework" / "painter" / "engine" / "measure.py").read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names} | \
               {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert "page" not in imported and not any(m and m.endswith("page") for m in imported)
