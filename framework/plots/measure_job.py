"""The measurement store's job (round 44 P0.2, split from measures.py): a point's YODA read once and every observable
measured under every lens, each entry shaped here (what is `missing`, `refused`, `set_level`, which numbers it holds) and
written with 17 significant digits. Its bytes are in every measurement's key (measures.CODE), so a change here measures
every point again; measures.py, the listing and the sets, is in none.

Rank 4. numpy and the engine are imported inside functions.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import replace
from pathlib import Path

from core.primitives.errors import HeimdallError

#: A measurement's numbers, in the order its entry holds them.
TOTALS = ("bins", "area", "area_err", "ref_area", "cmp_area", "abs_area", "chi2", "ratio_area", "ratio_sum",
          "ratio_width", "ndf", "compared", "left_out")
#: The store's file format (measures.FORMAT re-exports it).
FORMAT = 1


# ── the job ─────────────────────────────────────────────────────────────────────────────────────

def measure_point(yoda: str, point: str, chosen: list, lenses: list, refs: dict, code: str, *, writes) -> int:
    """A point's job: its YODA read once, every observable measured under every lens, a file a lens (`writes`, in
    the order of `lenses`). An object the point lacks is an entry `missing`, one the engine refuses `refused: <why>`.
    The observables measured."""
    from painter.engine import load
    from painter.engine.measure import measure
    from stats.reference import bins_sha
    from core.primitives import hepfiles
    reader = load.Reader()
    have = set(hepfiles.objects(Path(yoda)))
    raws = hepfiles.raw_twins(Path(yoda))
    series = {}
    for name, obj, _ in chosen:
        if obj in have and obj not in series:
            series[obj] = load.series(reader, yoda, obj, raw=("/RAW" + obj) if "/RAW" + obj in raws else None)
    for lens, target in zip(lenses, writes):
        entries = {}
        for name, obj, window in chosen:
            ref = refs[lens.key][name]
            if obj not in series:
                entries[name] = {"missing": True}
                continue
            curve = series[obj]
            own = replace(lens, window=window) if window else lens
            key = _key(bins_sha(curve) + _raw_sha(curve), ref.identity, ref.sha256, own.key, code)
            if ref.set_level:                               # the set's ensemble is its reference (P3.2): its bins
                try:
                    own_bins = measure(curve, curve, own)       # the curve as the lens shapes it: its own reference
                except HeimdallError as error:
                    entries[name] = {"key": key, "reference": ref.identity, "set_level": True, "refused": error.message}
                    continue
                entries[name] = {"key": key, "reference": ref.identity, "set_level": True,
                                 **{k: v for k, v in _numbers(measure(curve, None, own)).items() if k != "measured"},
                                 "curve": [list(row[:4]) for row in own_bins.measured]}
                continue
            try:
                numbers = measure(curve, ref.series, own)
            except HeimdallError as error:
                entries[name] = {"key": key, "reference": ref.identity, "refused": error.message}
                continue
            entries[name] = {"key": key, "reference": ref.identity, "reference_sha": ref.sha256, **_numbers(numbers)}
        _write(Path(target), {"format": FORMAT, "point": point, "lens": lens.described(), "lens_key": lens.key,
                              "code": code, "observables": entries})
    return len(chosen)


def _key(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def _raw_sha(curve) -> str:
    return hashlib.sha256(curve.raw.tobytes()).hexdigest() if len(curve.raw) else ""


def _numbers(s) -> dict:
    """A Statistics as an entry holds it: each total, and the compared bins (lo, hi, y, err, ref y, ref err)."""
    out = {name: getattr(s, name) for name in TOTALS}
    if not out["left_out"]:
        del out["left_out"]
    out["measured"] = [list(row) for row in s.measured]
    return out


def _exact(value) -> str:
    """A number as an entry holds it: 17 significant digits (V255), null for NaN."""
    if isinstance(value, bool) or isinstance(value, int):
        return json.dumps(value)
    if isinstance(value, float):
        return "%.17g" % value if math.isfinite(value) else "null"
    if isinstance(value, list):
        return "[" + ", ".join(_exact(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)}: {_exact(v)}" for k, v in value.items()) + "}"
    return json.dumps(value)


def _write(path: Path, body: dict) -> None:
    from stats.table import _whole
    path.parent.mkdir(parents=True, exist_ok=True)
    _whole(path, _exact(body) + "\n")
