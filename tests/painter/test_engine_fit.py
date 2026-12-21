"""Round 31 P5e.1: the fit engine, plot/engine/fit.py: known parameters recovered from generated bins, an invalid fit
said, an expression parsed and never evaluated."""

from __future__ import annotations

import math

import numpy as np
import pytest

from painter.engine import fit
from painter.engine.series import Series
from core.primitives.errors import HeimdallError


def _bins(f, edges, error=0.05, seed=7):
    """Bins of f at their centres, each moved by a Gaussian of `error` × |f| (at least 0.01), with that error."""
    edges = np.asarray(edges, dtype=float)
    x = 0.5 * (edges[:-1] + edges[1:])
    truth = f(x)
    err = np.maximum(error * np.abs(truth), 0.01)
    y = truth + np.random.default_rng(seed).normal(0.0, err)
    return Series(lo=edges[:-1], hi=edges[1:], y=y, err=err, err_lo=err, err_hi=err, label="s")


def test_a_polynomial_is_recovered_within_its_errors_by_numpy_alone():
    s = _bins(lambda x: 2.0 + 0.5 * x - 0.1 * x * x, np.linspace(0, 10, 41))
    result = fit.fit(s, "pol2")
    assert result.valid and result.names == ("c0", "c1", "c2") and result.ndf == 40 - 3
    for truth, value, error in zip((2.0, 0.5, -0.1), result.values, result.errors):
        assert abs(value - truth) < 2 * error
    assert 0.3 < result.chi2 / result.ndf < 3


def test_a_range_takes_the_bins_inside_it_alone():
    s = _bins(lambda x: 3.0 + 0 * x, np.linspace(0, 10, 11))
    result = fit.fit(s, "pol0", (2.0, 5.0))
    assert result.ndf == 3 - 1 and result.range == (2.0, 5.0)


def test_too_few_bins_make_an_invalid_fit_that_says_why():
    s = _bins(lambda x: 1.0 + x, [0.0, 1.0, 2.0])
    result = fit.fit(s, "pol3")
    assert not result.valid and "2 bin(s) for 4 parameter(s)" in result.message and math.isnan(result.values[0])


def test_a_gauss_and_an_expression_are_recovered_by_iminuit():
    pytest.importorskip("iminuit")
    s = _bins(lambda x: 50 * np.exp(-0.5 * ((x - 4.0) / 1.5) ** 2), np.linspace(-2, 10, 49))
    result = fit.fit(s, "gauss")
    assert result.valid and result.names == ("a", "mu", "sigma")
    for truth, value, error in zip((50.0, 4.0, 1.5), result.values, result.errors):
        assert abs(value - truth) < 3 * error
    line = fit.fit(_bins(lambda x: 4.0 * x ** 0.5, np.linspace(1, 9, 33)), "k * x ** p", start={"p": 0.4})
    assert line.valid and line.names == ("k", "p") and abs(line.values[1] - 0.5) < 3 * line.errors[1]
    low, high = line.band([2.0, 5.0])
    assert np.all(low < line.at([2.0, 5.0])) and np.all(line.at([2.0, 5.0]) < high)


def test_without_iminuit_a_model_past_the_polynomials_is_invalid_and_says_so(monkeypatch):
    import builtins
    real = builtins.__import__
    monkeypatch.setattr(builtins, "__import__",
                        lambda name, *a, **k: (_ for _ in ()).throw(ImportError(name)) if name == "iminuit" else real(name, *a, **k))
    result = fit.fit(_bins(lambda x: 2 * np.exp(0.1 * x), np.linspace(0, 5, 11)), "exp")
    assert not result.valid and "needs iminuit" in result.message


@pytest.mark.parametrize("text", ["__import__('os')", "x.real", "open(x)", "[x]", "a if x else b", "x < 1", "exp(x, 2)"])
def test_an_expression_holds_only_names_numbers_and_the_operations(text):
    with pytest.raises(HeimdallError, match="may not|is not an expression"):
        fit.check(text)


def test_an_expressions_parameters_are_its_names_but_x_in_order():
    names, f = fit.model_of("amp * exp(-x / tau) + base")
    assert names == ("amp", "tau", "base")
    assert f(np.array([0.0, 1.0]), np.array([2.0, 1.0, 0.5])).tolist() == pytest.approx([2.5, 2 * math.exp(-1) + 0.5])
