"""libm's functions with C's answers where Python's `math` raises: log10(0) is −inf, of a negative number or NaN NaN;
pow past the largest double is ±inf; sqrt of a negative number NaN. Otherwise `math`'s own, which is libm's, so every
number is Paint's to the last bit."""

from __future__ import annotations

import math


def log10(v: float) -> float:
    if v > 0 or v != v:
        return math.log10(v) if v != math.inf else math.inf
    return -math.inf if v == 0 else math.nan


def pow(base: float, exponent: float) -> float:   # noqa: A001 (C's name)
    try:
        return math.pow(base, exponent)
    except OverflowError:
        return math.inf
    except ValueError:
        return math.nan


def sqrt(v: float) -> float:
    return math.sqrt(v) if v >= 0 else (math.nan if v < 0 or v != v else math.sqrt(v))
