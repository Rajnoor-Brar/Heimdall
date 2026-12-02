"""A curve as the engine holds it: its bins' edges, values and errors (Paint's Series, Transform.hh)."""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np


def _array(values) -> np.ndarray:
    out = np.array(values, dtype=np.float64)
    out.setflags(write=False)
    return out


@dataclass(frozen=True)
class Series:
    """One curve's bins, float64, read-only. `err` is what Paint drew and compared with (a graph's: the mean of its low
    and high errors, Q20); `err_lo` and `err_hi` are the errors below and above as the input had them. `raw`: each bin's
    raw entries (min_entries), empty when unknown. `band_lo`, `band_hi`: a band curve's envelope (V69), empty: none.
    `categories`: a categorical axis's names, bin i at i ± ½ (round 27); `integer`: a discrete integer axis, value n at
    n ± ½ (where it is drawn is the style's axes.x.integer). `stat_lo`, `stat_hi`: the statistical part of the errors
    below and above, where the input's Estimate carries a `stat` source (round 32 C1), empty: none; drawn only, never
    measured (Q20). `flow_lo`, `flow_hi`: a histogram's under- and overflow (round 32 C7), NaN for anything else;
    shown only, never measured."""
    lo: np.ndarray
    hi: np.ndarray
    y: np.ndarray
    err: np.ndarray
    err_lo: np.ndarray
    err_hi: np.ndarray
    raw: np.ndarray = field(default_factory=lambda: _array([]))
    label: str = ""
    data: bool = False
    band_lo: np.ndarray = field(default_factory=lambda: _array([]))
    band_hi: np.ndarray = field(default_factory=lambda: _array([]))
    categories: tuple = ()
    integer: bool = False
    stat_lo: np.ndarray = field(default_factory=lambda: _array([]))
    stat_hi: np.ndarray = field(default_factory=lambda: _array([]))
    flow_lo: float = math.nan
    flow_hi: float = math.nan

    def __post_init__(self):
        object.__setattr__(self, "categories", tuple(str(c) for c in self.categories))
        for name in ("lo", "hi", "y", "err", "err_lo", "err_hi", "raw", "band_lo", "band_hi", "stat_lo", "stat_hi"):
            object.__setattr__(self, name, _array(getattr(self, name)))

    def __len__(self) -> int:
        return len(self.y)

    def but(self, **changes) -> Series:
        """A copy with these fields changed."""
        return replace(self, **changes)

    @property
    def band(self) -> bool:
        return len(self.band_lo) > 0
