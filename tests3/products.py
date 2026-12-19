"""Two runs' products compared (round 62): YODA by each object's numbers, ROOT by its histograms' contents. Plain
Python, no pytest, so `tests3/m1/compare.py` reads it as the staff's tests do."""

from __future__ import annotations

from pathlib import Path

#: How near a finalised value of the worker's run is to today's. A deal group (`App_Pythia`'s `A+B+C`) gives each event to
#: the first copy that is free, so which copy analyses which event follows the timing, and the merged estimates' last
#: digit with it; the /RAW/ sums do not move, and are compared exactly.
NEAR = 1e-6


def read_yoda(path: Path) -> dict:
    """Each object's numbers: a histogram's or counter's bins as (sumW, sumW2, entries), an estimate's as (value,
    error)."""
    import yoda
    out = {}
    for name, obj in sorted(yoda.read(str(path)).items()):
        bins = list(obj.bins()) if hasattr(obj, "bins") else [obj]
        if len(bins) and hasattr(bins[0], "sumW2"):
            out[name] = [(b.sumW(), b.sumW2(), b.numEntries()) for b in bins]
        else:
            out[name] = [(b.val(), b.totalErrAvg() if b.numErrs() else 0.0) for b in bins]
    return out


def read_root(path: Path) -> dict:
    import uproot
    with uproot.open(path) as file:
        return {name: [*zip(file[name].values().tolist(), file[name].errors().tolist())]
                for name, kind in sorted(file.classnames().items()) if kind.startswith("TH")}


def differing(ours: dict, theirs: dict) -> list[str]:
    """The objects that differ: a /RAW/ one in any bit, any other past NEAR (NaN equal to NaN)."""
    import numpy as np
    if ours.keys() != theirs.keys():
        return sorted(ours.keys() ^ theirs.keys())
    wrong = []
    for name in ours:
        a, b = np.array(ours[name], dtype=float), np.array(theirs[name], dtype=float)
        exact = name.startswith("/RAW/")
        if a.shape != b.shape or not (np.array_equal(a, b, equal_nan=True) if exact
                                      else np.allclose(a, b, rtol=NEAR, atol=0.0, equal_nan=True)):
            wrong.append(name)
    return wrong


def products(results: Path) -> dict[str, Path]:
    """Every `.yoda` and `.root` under `results`, by its path there: every library entry's has the same name."""
    return {str(p.relative_to(results)): p for p in results.rglob("*") if p.suffix in (".yoda", ".root") and p.is_file()}
