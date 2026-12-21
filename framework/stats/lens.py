"""A lens: how a curve is looked at before it is measured (design 20 A5, round 42 S-3; doc:plots-statistics).

A number belongs to (point, observable, lens) (A1). A lens says how a curve and its reference are made ready: which
bins are voided, how the curve is normalised, over which x window it is measured, what it is compared with and how its
bins are matched to the reference's. `[stats.lenses.<name>]` names one; the default, `drawn`, is `[plot]`'s curve
keys with `[stats]`'s same-named keys over them, so a page and its numbers agree. `Lens.key` is what a measurement is
keyed by (I1), never its name.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass

from core.primitives.errors import HeimdallError, did_you_mean

#: The default lens's name.
DRAWN = "drawn"
NORMALISE = (False, "area", "data", "reference", "first")
WINDOWS = ("reference", "full")
REBIN = ("exact", "nested")
CENTRES = ("mid", "barycentre")
#: A lens table's keys (`[stats.lenses.<name>]`).
KEYS = ("normalise", "window", "pad", "void_empty", "min_entries", "reference", "fallback", "rebin", "logx", "centres")
#: [stats]'s keys read into the default lens, each with its place in [plot]'s tree (today's STATS_PAGE_KEYS).
PLOT_KEYS = {"normalise": ("curves", "normalise"), "void_empty": ("curves", "void_empty"),
             "min_entries": ("curves", "min_entries"), "auto_range": ("axes", "auto_range"),
             "range_pad": ("axes", "range_pad")}
#: Their schema defaults (`schema/run.toml`; test_lens holds them to it): an unset key is its default, as a page draws it.
PLOT_DEFAULTS = {"normalise": False, "void_empty": False, "min_entries": 0, "auto_range": True, "range_pad": 0}


@dataclass(frozen=True)
class Lens:
    """How a curve is looked at (A5). `normalise`: False, "area" (unit area, the reference too), "data" or "reference"
    (the curve at the reference's area over the reference's span), "first" (each at its first finite bin). `window`:
    "reference" (the reference's filled bins, `pad` of its bins either side), "full" (every bin of the curve and its
    reference), or (lo, hi). `void_empty`, `min_entries`: a bin voided as a page voids it, over the curve and a point
    reference (data is never voided). `reference`: "data", "point:<name>" or "none"; `fallback`: a filter naming the
    point a reference falls back to where there is no data, else None (the ensemble, set-level, K6). `rebin`: "exact"
    (a reference bin compared where the curve's bins tile it, today's) or "nested" (also where the reference's bins tile
    a coarser curve bin); never interpolated. `logx`: the ratio's widths in log10 x. `centres`: where a bin sits in x
    for tilt and roughness (E6)."""
    name: str = DRAWN
    normalise: object = False
    window: object = "reference"
    pad: int = 0
    void_empty: bool = False
    min_entries: int = 0
    reference: str = "data"
    fallback: tuple | None = None
    rebin: str = "exact"
    logx: bool = False
    centres: str = "mid"

    @property
    def key(self) -> str:
        """The sha256 of what the lens does (its name left out: two names for one lens measure once)."""
        body = {k: v for k, v in asdict(self).items() if k != "name"}
        return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def described(self) -> dict:
        """The lens as a record says it: its name and every key."""
        out = asdict(self)
        out["window"] = list(self.window) if isinstance(self.window, tuple) else self.window
        out["fallback"] = dict(self.fallback) if self.fallback else None
        return out

    @classmethod
    def of(cls, stats: dict | None, plot: dict | None, name: str | None = None) -> "Lens":
        """The lens `name` (else `[stats] lens`, else `drawn`): the default from `[plot]`'s curve keys, `[stats]`'s
        same-named keys over them (auto_range: window "reference", else "full"; range_pad: its pad); a
        `[stats.lenses.<name>]` table laid over that. An unknown name, key or value is refused."""
        stats, plot = dict(stats or {}), dict(plot or {})
        name = name or stats.get("lens", DRAWN)
        given = {key: _plot_key(plot, *path) for key, path in PLOT_KEYS.items()}
        given.update({key: stats[key] for key in PLOT_KEYS if key in stats})
        given = {key: PLOT_DEFAULTS[key] if value is None else value for key, value in given.items()}
        base = {"normalise": given["normalise"] if given["normalise"] is not None else False,
                "window": "reference" if given["auto_range"] else "full",
                "pad": int(given["range_pad"] or 0), "void_empty": bool(given["void_empty"]),
                "min_entries": int(given["min_entries"] or 0), "centres": stats.get("centres", "mid")}
        tables = stats.get("lenses") or {}
        if name != DRAWN and name not in tables:
            raise HeimdallError(f"no lens '{name}'", where="[stats] lens",
                                hint=did_you_mean(name, [DRAWN, *tables]) or f"lenses: {', '.join([DRAWN, *tables])}")
        table = tables.get(name, {})
        where = f"[stats.lenses.{name}]"
        unknown = [k for k in table if k not in KEYS]
        if unknown:
            raise HeimdallError(f"{where} has no key '{unknown[0]}'", where=where,
                                hint=did_you_mean(unknown[0], list(KEYS)) or f"its keys: {', '.join(KEYS)}")
        return checked(cls(name=name, **{**base, **table}), where)


def _plot_key(plot: dict, table: str, key: str):
    value = (plot.get(table) or {}).get(key)
    return None if value == "default" else value


def checked(lens: Lens, where: str) -> Lens:
    """The lens with its values checked and made canonical (a window a tuple, a fallback a sorted tuple of pairs)."""
    def refuse(key, value, allowed):
        raise HeimdallError(f"{where} {key} = {value!r} is not one of {', '.join(map(repr, allowed))}", where=where)
    if lens.normalise not in NORMALISE:
        refuse("normalise", lens.normalise, NORMALISE)
    window = lens.window
    if isinstance(window, (list, tuple)):
        if len(window) != 2 or not all(isinstance(v, (int, float)) for v in window) or not window[0] < window[1]:
            raise HeimdallError(f"{where} window = {window!r} is not [lo, hi] with lo < hi", where=where)
        window = (float(window[0]), float(window[1]))
    elif window not in WINDOWS:
        refuse("window", window, (*WINDOWS, "[lo, hi]"))
    if lens.rebin not in REBIN:
        refuse("rebin", lens.rebin, REBIN)
    if lens.centres not in CENTRES:
        refuse("centres", lens.centres, CENTRES)
    reference = lens.reference
    if not isinstance(reference, str) or not (reference in ("data", "none") or reference.startswith("point:")
                                              and reference[len("point:"):]):
        refuse("reference", reference, ("data", "point:<name>", "none"))
    fallback = lens.fallback
    if fallback is not None:
        if not isinstance(fallback, (dict, tuple)) or not fallback:
            raise HeimdallError(f"{where} fallback is a filter, {{ quantity = tag, … }}", where=where)
        fallback = tuple(sorted((str(k), v if isinstance(v, str) else tuple(v)) for k, v in dict(fallback).items()))
    if int(lens.pad) < 0 or int(lens.min_entries) < 0:
        raise HeimdallError(f"{where} pad and min_entries are 0 or more", where=where)
    return Lens(lens.name, lens.normalise, window, int(lens.pad), bool(lens.void_empty), int(lens.min_entries), reference,
                fallback, lens.rebin, bool(lens.logx), lens.centres)
