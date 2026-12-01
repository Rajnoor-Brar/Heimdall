"""The engine's curves as Paint loaded them (round 23 P1.1): every golden's `loaded`, exactly."""

from __future__ import annotations

import pytest

from paint_goldens import answers, file_of, same
from plot.engine import load

LOADED = {name: a for name, a in answers().items() if a["loaded"].get("curves")}


def _read(reader, entry: dict, data: bool = False):
    return load.series(reader, file_of(entry["yoda"]), entry["path"], data=data, raw=entry.get("raw"))


@pytest.mark.parametrize("name", sorted(LOADED))
def test_each_curve_band_and_data_is_what_paint_loaded(name):
    golden, reader = LOADED[name], load.Reader()
    pairs = [(c, w) for c, w in zip(golden["yoda"]["curves"], golden["loaded"]["curves"])]
    pairs += [(m, w) for c, ws in zip(golden["yoda"]["curves"], golden["loaded"]["bands"]) for m, w in zip(c["band"], ws)]
    if golden["yoda"].get("data"):
        pairs.append((golden["yoda"]["data"], golden["loaded"]["data"]))
    for entry, want in pairs:
        got = load.as_arrays(_read(reader, entry, data=entry is golden["yoda"].get("data")))
        for key in ("lo", "hi", "y", "err"):
            assert same(got[key], want[key]), (entry["path"], key, got[key].tolist(), want[key])
        if "raw" in want:
            assert same(got["raw"], want["raw"]), (entry["path"], "raw")


def test_a_graphs_error_is_the_mean_of_its_low_and_high_and_both_are_kept():
    golden = answers()["data_graph_asymmetric"]
    data = _read(load.Reader(), golden["yoda"]["data"], data=True)
    assert same(data.err_lo, golden["loaded"]["data"]["err_lo"]) and same(data.err_hi, golden["loaded"]["data"]["err_hi"])
    assert same(data.err, 0.5 * (data.err_lo + data.err_hi)) and data.data


def test_a_file_is_read_once_a_drawing(monkeypatch):
    import yoda
    calls = []
    real = yoda.read
    monkeypatch.setattr(yoda, "read", lambda path, *a, **k: calls.append(path) or real(path, *a, **k))
    reader, entry = load.Reader(), answers()["void_empty"]["yoda"]["curves"][0]
    _read(reader, entry), _read(reader, entry)
    assert len(calls) == 1


def test_an_object_the_file_has_not_is_said():
    from runner.errors import HeimdallError
    entry = answers()["void_empty"]["yoda"]["curves"][0]
    with pytest.raises(HeimdallError, match="has no /nowhere"):
        load.series(load.Reader(), file_of(entry["yoda"]), "/nowhere")


def _discrete(where, axis, values, estimate=False):
    """A YODA file of one discrete-axis object at /d, each bin's value `values[i]` (a histogram: filled with that weight)."""
    yoda = pytest.importorskip("yoda")
    obj = (yoda.BinnedEstimate1D if estimate else yoda.BinnedHisto1D)(list(axis), "/d")
    for edge, value, b in zip(axis, values, obj.bins()):
        if estimate:
            b.setVal(value), b.setErr(0.5)
        else:
            obj.fill(edge, value)
    target = where / "discrete.yoda"
    yoda.write([obj], str(target))
    return target


@pytest.mark.parametrize("estimate", [False, True])
def test_a_categorical_axis_loads_its_names_and_a_bin_a_place(scratch, estimate):
    """Round 27 P5a.3: a BinnedHisto<s> (or BinnedEstimate<s>) loads bin i at [i − ½, i + ½] with its names."""
    s = load.series(load.Reader(), _discrete(scratch, ["pp", "pA", "AA"], [1.0, 2.0, 3.0], estimate), "/d")
    assert s.categories == ("pp", "pA", "AA") and not s.integer
    assert s.lo.tolist() == [-0.5, 0.5, 1.5] and s.hi.tolist() == [0.5, 1.5, 2.5] and s.y.tolist() == [1.0, 2.0, 3.0]
    assert s.err.tolist() == ([0.5] * 3 if estimate else [1.0, 2.0, 3.0])


def test_an_integer_axis_loads_each_value_as_one_bin_about_it(scratch):
    """Round 27 P5a.4: a BinnedHisto<i> loads value n at [n − ½, n + ½], gaps kept, `integer` set."""
    s = load.series(load.Reader(), _discrete(scratch, [1, 2, 5], [1.0, 0.0, 4.0]), "/d")
    assert s.integer and s.categories == ()
    assert s.lo.tolist() == [0.5, 1.5, 4.5] and s.hi.tolist() == [1.5, 2.5, 5.5] and s.y.tolist() == [1.0, 0.0, 4.0]
