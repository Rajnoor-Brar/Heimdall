"""Two runs' products compared (round 62): YODA by each object's numbers, ROOT by its histograms' contents. Plain
Python, no pytest, so `tests3/m1/compare.py` reads it as the staff's tests do."""

from __future__ import annotations

import re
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


#: What a Run draws (round 64 P10s): its pages (`plots/`) and their numbers and the stats table (`statistics/`).
DRAWN = ("plots", "statistics")


def pages(results: Path) -> dict[str, Path]:
    """Every file the plot and stats stages wrote under `results`, by its path there (a lock and hidden files aside)."""
    return {str(p.relative_to(results)): p for p in results.rglob("*")
            if p.is_file() and not p.name.startswith(".") and any(part in DRAWN for part in p.relative_to(results).parts)}


#: How near a drawn number is to today's: the statistics of products NEAR apart (a deal group's last digits, above),
#: which a set's costs and ranks carry about tenfold (the Demo: products 2.8e-7 apart, their statistics 2.8e-6).
DRAWN_NEAR = 1e-5
_NUMBER = re.compile(r"-?\d+\.\d+(?:[eE][-+]?\d+)?|-?\d+[eE][-+]?\d+")
#: A digest (a stamp, a code hash): what a set's numbers are stamped with hashes the code's text, and a copy's text is
#: not today's, so the stamps and what they seed differ by design (round 64 P10s, Implementation_Notes).
_DIGEST = re.compile(r"\b(?=[0-9a-f]*[a-f])[0-9a-f]{12,64}\b")


def page_differs(ours: Path, theirs: Path, roots: tuple[Path, Path]) -> bool:
    """Whether two drawn files differ: text with each run's own root said alike, its digests masked and its numbers
    DRAWN_NEAR apart; a PNG by its pixels; a PDF (its creation date its own) by its being there, and a statistics
    summary's page too: it prints its set's stamp, and its text is summary.html's, compared as text."""
    if ours.suffix == ".pdf" or (ours.suffix == ".png" and ours.parent.name == "summary"):
        return False
    if ours.suffix == ".png":
        import numpy as np
        from matplotlib import image
        a, b = image.imread(ours), image.imread(theirs)
        return a.shape != b.shape or not np.array_equal(a, b)
    try:
        a, b = ours.read_text(encoding="utf-8"), theirs.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ours.read_bytes() != theirs.read_bytes()
    a, b = (_DIGEST.sub("<digest>", t.replace(str(root), "<root>")) for t, root in ((a, roots[0]), (b, roots[1])))
    if _NUMBER.split(a) != _NUMBER.split(b):
        return True
    pairs = [(float(x), float(y)) for x, y in zip(_NUMBER.findall(a), _NUMBER.findall(b))]
    return any(abs(x - y) > DRAWN_NEAR * max(abs(x), abs(y)) for x, y in pairs)
