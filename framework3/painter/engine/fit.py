"""Fits of a curve's bins (round 31 P5e.1): `fit(series, model, range)`. pol0 to pol5 by weighted least squares in
numpy alone; exp, gauss, power and expressions in x by iminuit's MIGRAD on the bins' χ². An expression is parsed
by `ast` into a numpy function of x and its named parameters: names, numbers, + − × ÷ ** and exp, log, sqrt, sin,
cos; never `eval`."""

from __future__ import annotations

import ast
import math
from dataclasses import dataclass

import numpy as np

from core.primitives.errors import HeimdallError

from painter.engine.series import Series

FUNCS = {"exp": np.exp, "log": np.log, "sqrt": np.sqrt, "sin": np.sin, "cos": np.cos}
NAMED = {"exp": "a * exp(b * x)", "gauss": "a * exp(-0.5 * ((x - mu) / sigma) ** 2)", "power": "a * x ** b"}
POLYS = {f"pol{n}": n for n in range(6)}
OPS = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide, ast.Pow: np.power}


@dataclass(frozen=True)
class Fit:
    """A fit's result: its model and range, its parameters by name with their errors and covariance, χ² and ndf on the
    bins taken, and whether it is valid (`message` says why not)."""
    model: str
    range: tuple
    names: tuple
    values: tuple
    errors: tuple
    covariance: tuple
    chi2: float
    ndf: int
    valid: bool
    message: str = ""

    def at(self, x) -> np.ndarray:
        """The model's values at x with the fitted parameters."""
        return model_of(self.model)[1](np.asarray(x, dtype=float), np.asarray(self.values))

    def band(self, x) -> tuple[np.ndarray, np.ndarray]:
        """The model ±1σ at x, from the covariance (each parameter's derivative taken numerically)."""
        x = np.asarray(x, dtype=float)
        f, p = model_of(self.model)[1], np.asarray(self.values, dtype=float)
        centre = f(x, p)
        grads = []
        for i in range(len(p)):
            step = 1e-6 * max(abs(p[i]), 1.0)
            up, down = p.copy(), p.copy()
            up[i] += step
            down[i] -= step
            grads.append((f(x, up) - f(x, down)) / (2 * step))
        g = np.array(grads)                                     # parameters × points
        sigma = np.sqrt(np.maximum(np.einsum("ip,ij,jp->p", g, np.asarray(self.covariance), g), 0.0))
        return centre - sigma, centre + sigma

    def to_row(self) -> dict:
        """The fit as fits.csv's columns: model, range, χ², ndf, valid, and each parameter's value and error."""
        row = {"model": self.model, "lo": self.range[0], "hi": self.range[1], "chi2": self.chi2, "ndf": self.ndf,
               "valid": self.valid}
        for name, value, error in zip(self.names, self.values, self.errors):
            row[name], row[f"{name}_err"] = value, error
        return row


def _parsed(text: str):
    """An expression in x: its parameters by first appearance and a numpy function f(x, p). Anything but names, numbers,
    the four operations, ** and FUNCS is refused."""
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as error:
        raise HeimdallError(f"the fit model \"{text}\" is not an expression", hint=str(error.msg)) from None
    names = []

    def check(node):
        if isinstance(node, ast.Expression):
            return check(node.body)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return check(node.left), check(node.right)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return check(node.operand)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return None
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS \
                and len(node.args) == 1 and not node.keywords:
            return check(node.args[0])
        if isinstance(node, ast.Name) and node.id not in FUNCS:
            if node.id != "x" and node.id not in names:
                names.append(node.id)
            return None
        raise HeimdallError(f"the fit model \"{text}\" holds what a model may not: {ast.unparse(node)}",
                            hint="names, numbers, + - * / **, and " + ", ".join(FUNCS))
    check(tree)
    at = {n: i for i, n in enumerate(names)}

    def value(node, x, p):
        if isinstance(node, ast.BinOp):
            return OPS[type(node.op)](value(node.left, x, p), value(node.right, x, p))
        if isinstance(node, ast.UnaryOp):
            v = value(node.operand, x, p)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.Constant):
            return float(node.value)
        if isinstance(node, ast.Call):
            return FUNCS[node.func.id](value(node.args[0], x, p))
        return x if node.id == "x" else p[at[node.id]]

    def f(x, p):
        with np.errstate(all="ignore"):
            return np.broadcast_to(np.asarray(value(tree.body, x, p), dtype=float), np.shape(x)).astype(float)
    return tuple(names), f


def model_of(model: str):
    """A model's parameter names and function f(x, p): a polynomial's c0…cn, a named one's, an expression's."""
    if model in POLYS:
        n = POLYS[model]
        return tuple(f"c{i}" for i in range(n + 1)), lambda x, p: np.polynomial.polynomial.polyval(x, p)
    return _parsed(NAMED.get(model, model))


def check(model: str) -> None:
    """Refuses a model that is neither pol0–pol5, a named one, nor an expression that parses (at plan time)."""
    model_of(model)


def _bins(series: Series, window) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The bins whose centres lie in `window`, finite and with an error above 0: their centres, values and errors."""
    x = 0.5 * (series.lo + series.hi)
    keep = np.isfinite(series.y) & np.isfinite(series.err) & (series.err > 0)
    if window is not None:
        keep &= (x >= window[0]) & (x <= window[1])
    return x[keep], np.asarray(series.y)[keep], np.asarray(series.err)[keep]


def _start(model: str, names: tuple, x, y, given: dict) -> list[float]:
    """Each parameter's first value: `given`'s, else a gauss's from the bins' moments, else 1 (an exp's b 0)."""
    guess = dict.fromkeys(names, 1.0)
    if model == "gauss" and len(y) and y.sum() > 0:
        mean = float((x * y).sum() / y.sum())
        guess.update(a=float(y.max()), mu=mean, sigma=max(math.sqrt(float((y * (x - mean) ** 2).sum() / y.sum())), 1e-9))
    elif model == "exp" and len(y):
        guess.update(a=float(y[0]) or 1.0, b=0.0)
    guess.update({k: float(v) for k, v in (given or {}).items() if k in guess})
    return [guess[n] for n in names]


def fit(series: Series, model: str, window=None, start: dict | None = None) -> Fit:
    """`model` fitted to `series`' bins in `window` (all, when None). A polynomial by weighted least squares (numpy);
    any other by iminuit's MIGRAD and HESSE on the χ². Never raises on a bad fit: it is returned invalid, with why."""
    names, f = model_of(model)
    x, y, err = _bins(series, window)
    span = (float(window[0]), float(window[1])) if window is not None else (float(series.lo.min()), float(series.hi.max()))
    k = len(names)
    empty = Fit(model, span, names, (math.nan,) * k, (math.nan,) * k, tuple((math.nan,) * k for _ in names),
                math.nan, len(x) - k, False)
    if len(x) < k:
        return _but(empty, message=f"{len(x)} bin(s) for {k} parameter(s)")
    if model in POLYS:
        a = np.vander(x, k, increasing=True) / err[:, None]
        try:
            cov = np.linalg.inv(a.T @ a)
        except np.linalg.LinAlgError:
            return _but(empty, message="the bins do not fix the polynomial")
        p = cov @ a.T @ (y / err)
        chi2 = float((((y - f(x, p)) / err) ** 2).sum())
        ok = bool(np.all(np.isfinite(cov)))
        return Fit(model, span, names, tuple(map(float, p)), tuple(map(float, np.sqrt(np.abs(np.diag(cov))))),
                   tuple(tuple(map(float, r)) for r in cov), chi2, len(x) - k, ok, "" if ok else "no covariance")
    try:
        from iminuit import Minuit
    except ImportError:
        return _but(empty, message=f"{model} needs iminuit, which this stack lacks (bifrost -python iminuit)")

    def chi2(*p):
        r = (y - f(x, np.asarray(p))) / err
        return float(np.sum(r * r)) if np.all(np.isfinite(r)) else 1e300
    m = Minuit(chi2, *_start(model, names, x, y, start), name=names)
    m.errordef = Minuit.LEAST_SQUARES
    m.migrad()
    m.hesse()
    valid = bool(m.valid and m.accurate)
    cov = np.array(m.covariance) if m.covariance is not None else np.full((k, k), math.nan)
    return Fit(model, span, names, tuple(float(v) for v in m.values), tuple(float(e) for e in m.errors),
               tuple(tuple(map(float, r)) for r in cov), float(m.fval), len(x) - k, valid,
               "" if valid else "MIGRAD did not converge" if not m.valid else "its covariance is not accurate")


def _but(fit: Fit, **changes) -> Fit:
    from dataclasses import replace
    return replace(fit, **changes)
