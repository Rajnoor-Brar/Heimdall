"""framework/plot/figures/derive.py's paths no other test reached: a scan figure's numbers (`scan_value`, V85) and a
derived figure's y projection (V87), over small YODA files written by YODA's Python here, against sums by hand."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.primitives import plugins

REPO = Path(__file__).resolve().parents[2]
yoda = pytest.importorskip("yoda")


@pytest.fixture(scope="module")
def derive():
    return plugins.load(REPO / "framework3" / "painter" / "figures" / "derive.py", "derive")


def histogram():
    """/A/h: 4 bins over [0, 4): weights 2 at 0.5, 1 and 1 at 1.5, 0.5 at 3.5 (sum 4.5, sum of squares 6.25)."""
    h = yoda.Histo1D(4, 0, 4, "/A/h")
    for x, w in ((0.5, 2), (1.5, 1), (1.5, 1), (3.5, 0.5)):
        h.fill(x, w)
    return h


def written(tmp_path: Path, *objects) -> str:
    path = tmp_path / "point.yoda"
    yoda.write(list(objects), str(path))
    return str(path)


def test_entries_with_no_glob_are_the_event_count(derive, tmp_path):
    count = yoda.Counter("/RAW/_EVTCOUNT")
    for _ in range(9):
        count.fill(1)
    assert derive.scan_value(written(tmp_path, histogram(), count), "entries") == (9.0, 3.0)
    with pytest.raises(ValueError, match="has no /RAW/_EVTCOUNT"):
        derive.scan_value(written(tmp_path, histogram()), "entries")


def test_entries_with_a_glob_are_its_raw_twins_and_refused_without_one(derive, tmp_path):
    raw = yoda.Histo1D(4, 0, 4, "/RAW/A/h")
    for x in (0.5, 0.5, 1.5, 2.5):
        raw.fill(x)
    assert derive.scan_value(written(tmp_path, histogram(), raw), "entries", "h") == (4.0, 2.0)
    with pytest.raises(ValueError, match="/A/h has no raw histogram to count entries of"):
        derive.scan_value(written(tmp_path, histogram()), "entries", "h")


def test_a_histograms_integral_and_mean_are_its_own(derive, tmp_path):
    source = written(tmp_path, histogram())
    assert derive.scan_value(source, "integral", "h") == pytest.approx((4.5, 2.5))
    mean, error = derive.scan_value(source, "mean", "h")
    assert mean == pytest.approx((2 * 0.5 + 2 * 1.5 + 0.5 * 3.5) / 4.5) and error > 0     # its x mean, YODA's


def test_an_estimates_integral_and_mean_are_summed_over_its_bins(derive, tmp_path):
    estimate = histogram().mkEstimate()
    estimate.setPath("/A/e")
    source = written(tmp_path, estimate)
    value, error = derive.scan_value(source, "integral", "e")                  # Σ value × width; errors in quadrature
    assert value == pytest.approx(2 + 2 + 0 + 0.5) and error == pytest.approx((4 + 2 + 0 + 0.25) ** 0.5)
    assert derive.scan_value(source, "mean", "e") == pytest.approx(((0.5 * 2 + 1.5 * 2 + 3.5 * 0.5) / 4.5, 0.0))


def test_sigma_is_the_cross_section_and_refused_without_one(derive, tmp_path):
    xsec = yoda.Estimate0D("/_XSEC")
    xsec.setVal(12.5)
    xsec.setErr([-0.5, 0.5])
    assert derive.scan_value(written(tmp_path, histogram(), xsec), "sigma") == (12.5, 0.5)
    with pytest.raises(ValueError, match="has no /_XSEC"):
        derive.scan_value(written(tmp_path, histogram()), "sigma")


def rows(text: str) -> list[tuple[float, ...]]:
    """A Scatter2D's points (x, x−, x+, y, y−, y+) from YODA text."""
    body = text.split("---\n", 1)[1].split("END", 1)[0]
    return [tuple(float(v) for v in line.split()) for line in body.splitlines() if line and not line.startswith("#")]


@pytest.mark.parametrize("as_estimate", [False, True])
def test_projection_y_sums_each_y_bin_over_x(derive, tmp_path, as_estimate):
    """A 2×2 object over [0, 2)²: weights 1 at (0.5, 0.5), 2 at (1.5, 0.5), 4 at (0.5, 1.5). Summed over x: the y bin
    [0, 1) holds 3 (error √(1 + 4)), [1, 2) holds 4 (error 4); an estimate's values × its x widths (1) the same."""
    h2 = yoda.Histo2D(2, 0, 2, 2, 0, 2, "/A/h2")
    for x, y, w in ((0.5, 0.5, 1), (1.5, 0.5, 2), (0.5, 1.5, 4)):
        h2.fill(x, y, w)
    ao = h2
    if as_estimate:
        ao = h2.mkEstimate()
        ao.setPath("/A/h2")
    text = derive.derive(written(tmp_path, ao), [("py", "projection-y", ["h2"])])
    assert "/FIGURES/py" in text
    got = rows(text)
    assert [r[:4] for r in got] == [(0.5, 0.5, 0.5, 3.0), (1.5, 0.5, 0.5, 4.0)]
    assert got[0][4] == pytest.approx(5 ** 0.5) and got[1][4] == pytest.approx(4.0)
    with pytest.raises(ValueError, match="projects a 2D object"):
        derive.derive(written(tmp_path, histogram()), [("py", "projection-y", ["h"])])
