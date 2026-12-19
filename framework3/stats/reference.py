"""What a curve is compared with, resolved per observable to an identity (design 20 A5, K6; round 42 S-3).

A reference is `data:<file>#<path>` (the Run's data map: `[plot.data].map`, `rivet:<Analysis>` among its values),
`point:<name>` (one point of the Run, by the lens's `point:<selector>` or, where there is no data, its `fallback`
filter), or `ensemble:<set>`: the set's other points, computed by the set (P3), a diagnostic that never enters a cost.
Its `sha256` is over its bins, so a measurement is keyed by what it was compared with, never by a label.

The runner hands in what it knows (the stats package reads no runner module): `data(observable)`, the data's
(file, path) or None; `points`, each point's name and its quantities' tags; `read(file, path)` or `curve(point,
observable)`, the series.
"""

from __future__ import annotations

import fnmatch
import hashlib
from dataclasses import dataclass

import numpy as np

from core.primitives.errors import HeimdallError

DATA, POINT, ENSEMBLE, NONE = "data", "point", "ensemble", "none"


@dataclass(frozen=True)
class Reference:
    """A resolved reference: its kind, its `identity` (`data:<file>#<path>`, `point:<name>`, `ensemble:<set>`, or ""
    for none), its series (None for the ensemble, which the set computes, or for none), `sha256` over its bins, and
    `via`, how it was found (the lens's own, or its fallback)."""
    kind: str
    identity: str
    series: object = None
    sha256: str = ""
    via: str = ""

    @property
    def set_level(self) -> bool:
        return self.kind == ENSEMBLE


def shown(identity: str) -> str:
    """A reference as a reader reads it (round 42 P3.4: a figure's "against …", a report's table): `data (<its file's
    name>)`, a point's name, `the ensemble of <set>`; anything else (a page's label) as it is. The tables keep the
    identity whole."""
    kind, _, rest = str(identity or "").partition(":")
    if kind == DATA and rest:
        return f"data ({rest.partition('#')[0].replace(chr(92), '/').rsplit('/', 1)[-1]})"
    if kind == POINT and rest:
        return rest
    if kind == ENSEMBLE:
        return f"the ensemble of {rest}" if rest else "the ensemble"
    return str(identity or "")


def bins_sha(series) -> str:
    """sha256 over a series' edges, values and errors, as float64 bytes."""
    digest = hashlib.sha256()
    for name in ("lo", "hi", "y", "err"):
        digest.update(np.ascontiguousarray(getattr(series, name), dtype=np.float64).tobytes())
    return digest.hexdigest()


def selected(selector, points: dict, where: str) -> list[str]:
    """The points a selector names: a filter table `{quantity = tag or [tags]}` (each tag a glob), or a string, a
    point's name, a glob of names, or `quantity=tag` pairs joined by commas."""
    if isinstance(selector, (tuple, list)) and selector and isinstance(selector[0], tuple):
        selector = dict(selector)
    if isinstance(selector, dict):
        wanted = {q: [v] if isinstance(v, str) else list(v) for q, v in selector.items()}
    elif isinstance(selector, str) and "=" in selector:
        wanted = {}
        for part in selector.split(","):
            q, _, tag = part.partition("=")
            wanted.setdefault(q.strip(), []).append(tag.strip())
    elif isinstance(selector, str):
        return [name for name in points if fnmatch.fnmatchcase(name, selector)]
    else:
        raise HeimdallError(f"{where}: {selector!r} names no point", where=where)
    return [name for name, tags in points.items()
            if all(q in tags and any(fnmatch.fnmatchcase(str(tags[q]), t) for t in ts) for q, ts in wanted.items())]


def one_point(selector, points: dict, where: str) -> str:
    """The one point a selector names; none or several refused, naming the selector and what it matched."""
    found = selected(selector, points, where)
    if len(found) != 1:
        shown = dict(selector) if isinstance(selector, tuple) else selector
        raise HeimdallError(f"{where}: {shown!r} matches {len(found)} point(s){': ' + ', '.join(found) if found else ''}; "
                            "a reference is one point", where=where,
                            hint="narrow it with another quantity's tag" if found else
                            f"the Run's points: {', '.join(list(points)[:6])}{', …' if len(points) > 6 else ''}")
    return found[0]


def resolve(lens, observable: str, *, data, points: dict, read, curve, set_name: str = "") -> Reference:
    """`observable`'s reference under `lens`: "data" its data where the map has some, else the lens's fallback point,
    else the ensemble of `set_name` (set-level); "point:<selector>" that point; "none" none. `points`: name → {quantity:
    tag}. A selector matching no point or several is refused, naming it and the points (at plan time: the runner calls
    this as it lists)."""
    where = f"[stats.lenses.{lens.name}] reference"
    if lens.reference == NONE:
        return Reference(NONE, "")
    if lens.reference.startswith("point:"):
        name = one_point(lens.reference[len("point:"):], points, where)
        return _point(name, observable, curve, "reference")
    found = data(observable)
    if found is not None:
        file, path = found
        series = read(file, path)
        return Reference(DATA, f"data:{file}#{path}", series, bins_sha(series), "reference")
    if lens.fallback:
        name = one_point(lens.fallback, points, f"[stats.lenses.{lens.name}] fallback")
        return _point(name, observable, curve, "fallback")
    return Reference(ENSEMBLE, f"ensemble:{set_name}", via="no data, no fallback")


def _point(name: str, observable: str, curve, via: str) -> Reference:
    series = curve(name, observable)
    return Reference(POINT, f"point:{name}", series, bins_sha(series) if series is not None else "", via)
