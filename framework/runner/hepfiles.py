"""Reading the framework's HEP files (rank 0): YODA text, and where Rivet keeps its analyses (V60).

One reader for what plot.py, labels.py and execute.py each read for themselves before: a YODA file's
objects (gzip read transparently), its /RAW twins, a counter's entries, and the Rivet data directories
(build/Rivet first, then `rivet-config --datadir`, asked once per process). The runner stays standard
library (doc:runner): YODA's text is read with regular expressions, which is all these questions need.
"""

from __future__ import annotations

import functools
import gzip
import math
import re
import subprocess
from pathlib import Path

from .paths import work_build

#: Not pages: Rivet's run counters, and its raw and temporary twins.
COUNTERS = ("/_XSEC", "/_EVTCOUNT")
TECHNICAL = ("/RAW/", "/TMP/")
_BEGIN = re.compile(r"^BEGIN YODA_(?:ESTIMATE1D|HISTO1D|SCATTER2D)_V\d+ (\S+)$", re.M)
_BEGIN_2D = re.compile(r"^BEGIN YODA_(?:ESTIMATE2D|HISTO2D)_V\d+ (\S+)$", re.M)


@functools.lru_cache(maxsize=64)
def _text(path: str, mtime: int) -> str:
    if path.endswith(".h5"):
        return h5_text(path)
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
        return handle.read()


def yoda_text(path: Path) -> str:
    """A YODA file's text, .yoda.gz and .yoda.h5 included; read once per content (path and mtime)."""
    return _text(str(path), Path(path).stat().st_mtime_ns)


def h5_text(path: str) -> str:
    """A .yoda.h5 file's text, as YODA writes it (round 51, doc:live-formats): YODA's Python, imported here alone, reads
    it, so the questions asked of text are asked of it too. A file YODA cannot read is refused with YODA's own words and
    how to tell whether this YODA has HDF5 (its build's HAVE_HDF5), whose option the hint names."""
    import io
    import yoda
    try:
        objects = yoda.read(str(path))
    except Exception as error:
        from .errors import HeimdallError
        raise HeimdallError(f"YODA cannot read this .yoda.h5: {error}", where=str(path),
                            hint="a YODA built without HDF5 reads none (HAVE_HDF5 in $(yoda-config --includedir)/YODA/Config/"
                                 "BuildConfig.h): the `hdf5` option of recipes/toolkits/standard.toml builds it with it") from None
    out = io.StringIO()
    yoda.writeYODA(list(objects.values()), out)
    return out.getvalue()


def scatter_text(path: str, rows: list[tuple[float, float, float, float, float, float]]) -> str:
    """A Scatter2D as YODA text: rows (x, x−, x+, y, y−, y+), every digit kept."""
    body = "".join("\t".join(f"{v:.17g}" for v in row) + "\n" for row in rows)
    return (f"BEGIN YODA_SCATTER2D_V3 {path}\nPath: {path}\nTitle: \nType: Scatter2D\n---\n"
            f"# val1\terr1-\terr1+\tval2\terr2-\terr2+\n{body}END YODA_SCATTER2D_V3\n\n")


def root_rows(obj) -> list[tuple[float, float, float, float, float, float]] | None:
    """A ROOT object's points as a Scatter2D's rows: a TH1's or TProfile's bins (its edges, contents or means and
    errors), a TGraph's points (with their errors, when it has them); None for anything else."""
    name = obj.classname
    if name.startswith(("TH1", "TProfile")) and not name.startswith(("TProfile2D", "TProfile3D")):   # P4.1: a profile's means
        edges, values, errors = obj.axis().edges(), obj.values(), obj.errors()
        return [((lo + hi) / 2, (hi - lo) / 2, (hi - lo) / 2, float(y), float(e), float(e))
                for lo, hi, y, e in zip(edges[:-1], edges[1:], values, errors)]
    if name.startswith("TGraph"):
        x, y = obj.values("x"), obj.values("y")
        try:
            xl, xh, yl, yh = obj.errors("low", "x"), obj.errors("high", "x"), obj.errors("low", "y"), obj.errors("high", "y")
        except (AttributeError, TypeError, ValueError):
            xl = xh = yl = yh = [0.0] * len(x)
        return [tuple(float(v) for v in row) for row in zip(x, xl, xh, y, yl, yh)]
    return None


def root_curves(path: Path) -> tuple[dict[str, dict[str, list]], dict[str, str]]:
    """The curves a ROOT file holds, read with uproot (imported here alone: the rest of the runner stays standard
    library): ({point: {YODA path: rows}}, {point: its legend}). App_yd2rt's file (a `paths` tree) has a curve per
    point, its legend the swept values of its `points.json`; any other file one curve, "", of every TH1 and TGraph by
    its path. Not drawn: /RAW, /TMP, the counters, weight variations."""
    import json
    import uproot
    names: dict[str, str] = {}
    with uproot.open(path) as file:
        classes = {k.split(";")[0]: c for k, c in file.classnames().items()}     # recursive; directories too
        keys = set(classes)
        if "paths" not in keys:
            found = {"/" + k: root_rows(file[k]) for k, c in classes.items()
                     if not k.startswith("RAW/") and "/RAW/" not in k and not k.endswith("__entries")
                     and c.startswith(("TH1", "TGraph", "TProfile"))}
            return {"": {p: rows for p, rows in found.items() if rows}}, names
        table = file["paths"].arrays(library="np")
        if "points.json" in keys:
            try:
                for entry in json.loads(file["points.json"].member("fTitle"))["points"]:
                    swept = [v["label"] for v in entry["values"].values() if v.get("swept")]
                    names[entry["name"]] = ", ".join(swept) or entry["name"]
            except (ValueError, KeyError, TypeError):
                pass
        points = table["point"] if "point" in table else [""] * len(table["root_path"])
        curves: dict[str, dict[str, list]] = {}
        for point, rpath, ypath in zip(points, table["root_path"], table["yoda_path"]):
            ypath, rpath = str(ypath), str(rpath)
            if ypath.startswith(TECHNICAL) or ypath in COUNTERS or ypath.endswith("]") or rpath not in keys:
                continue
            rows = root_rows(file[rpath])
            if rows:
                curves.setdefault(str(point), {})[ypath] = rows
    return curves, names


def root_text(path: Path) -> str:
    """A ROOT file of one curve as YODA text (a plot document's member, round 49 P4): its TH1s and TGraphs as
    Scatter2Ds. A merged sweep's file (a curve per point) is refused: `heimdall u-res overlay` draws its curves."""
    curves, _ = root_curves(path)
    if len(curves) > 1:
        from .errors import HeimdallError
        raise HeimdallError(f"{Path(path).name} holds {len(curves)} points' curves, and a member is one curve", where=str(path),
                            hint=f"heimdall u-res overlay {path} draws each point's curve")
    found = next(iter(curves.values()), {})
    return "".join(scatter_text(p, rows) for p, rows in sorted(found.items()))


def objects(path: Path) -> list[str]:
    """The 1D objects that get pages: not /RAW or /TMP, not the counters, the nominal weight only (Sherpa
    writes a variation per extra weight, as /x[EXTRA__MEWeight])."""
    return [p for p in _BEGIN.findall(yoda_text(path))
            if not p.startswith(TECHNICAL) and p not in COUNTERS and not p.endswith("]")]


def objects_2d(path: Path) -> list[str]:
    """The 2D objects that get pages, as heat maps (V87): not /RAW or /TMP, the nominal weight only."""
    return [p for p in _BEGIN_2D.findall(yoda_text(path)) if not p.startswith(TECHNICAL) and not p.endswith("]")]


def edges(path: Path, obj: str) -> list[float] | None:
    """A 1D object's bin edges, from its `Edges(A1)` line; None when it has none (a Scatter2D) or is not in the file."""
    block = re.search(rf"^BEGIN YODA_\w+ {re.escape(obj)}\n(.*?)^END YODA", yoda_text(path), re.M | re.S)
    found = re.search(r"^Edges\(A1\): \[(.*?)\]", block.group(1), re.M) if block else None
    return [float(v) for v in found.group(1).split(",")] if found else None


def first_difference(a, b) -> int | None:
    """Where two binnings' edges first differ, as an edge index (the shorter's length when one runs out first); None
    when they are equal, each edge within a relative 1e-9."""
    if len(a) == len(b) and all(math.isclose(x, y, rel_tol=1e-9) for x, y in zip(a, b)):
        return None
    return next((i for i, (x, y) in enumerate(zip(a, b)) if not math.isclose(x, y, rel_tol=1e-9)), min(len(a), len(b)))


def base_path(path: str) -> str:
    """/photo_eic:R=0.4/d01-x01-y01 → /photo_eic/d01-x01-y01: the object without its analysis's options
    (a page is of the object; each variant is a curve on it)."""
    analysis, _, rest = path.strip("/").partition("/")
    return f"/{analysis.split(':')[0]}/{rest}"


def raw_twins(path: Path) -> set[str]:
    """The /RAW Histo1D twins a file has, whose entries App_yd2rt keeps (a ratio made in finalize has none)."""
    return set(re.findall(r"^BEGIN YODA_HISTO1D_V\d+ (/RAW/\S+)$", yoda_text(path), re.M))


_FILLABLE = re.compile(r"^BEGIN YODA_(?:HISTO[12]D|PROFILE[12]D)_V\d+ (\S+)\n(.*?)^END ", re.M | re.S)


def filled(path: Path, prefix: str = "/RAW/") -> tuple[int, int] | None:
    """(filled, all) of a YODA file's histograms and profiles under `prefix`, the nominal weight's (V195): a
    histogram is filled when a bin has entries (its rows' last column, numEntries). Counters (`_EVTCOUNT`,
    `_XSEC`) are not histograms. None when the file is not there."""
    if not Path(path).exists():
        return None
    count = full = 0
    for name, body in _FILLABLE.findall(yoda_text(path)):
        if not name.startswith(prefix) or name.endswith("]") or name.rsplit("/", 1)[-1].startswith("_"):
            continue
        count += 1
        rows = [line.split() for line in body.split("\n") if line and line[0] in "-+.0123456789"]
        full += any(row and _number(row[-1]) > 0 for row in rows)
    return full, count


def _number(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        return 0.0


def entries(path: Path, obj: str) -> float | None:
    """A counter's numEntries (`/RAW/_EVTCOUNT`), from the YODA text; None when the file has none."""
    if not Path(path).exists():
        return None
    match = re.search(re.escape(obj) + r"\n.*?# sumW[^\n]*\n\S+\s+\S+\s+(\S+)", yoda_text(path), re.S)
    return float(match.group(1)) if match else None


def xsec(path: Path, obj: str = "/_XSEC") -> float | None:
    """A YODA file's cross section, pb: the `/_XSEC` estimate's value (its first row after `# value`); None when the
    file or the object is not there."""
    if not Path(path).exists():
        return None
    match = re.search(r"BEGIN \S+ " + re.escape(obj) + r"\n.*?\n# value[^\n]*\n(\S+)", yoda_text(path), re.S)
    try:
        return float(match.group(1)) if match else None
    except ValueError:
        return None


@functools.cache
def rivet_dirs() -> tuple[Path, ...]:
    """Where analyses' .info, .plot and reference .yoda files are: build/Rivet, then Rivet's own."""
    places = [work_build() / "Rivet"]
    try:
        found = subprocess.run(["rivet-config", "--datadir"], capture_output=True, text=True, timeout=30, encoding="utf-8")
        places += [Path(p) for p in found.stdout.strip().split(":") if p]
    except (OSError, subprocess.SubprocessError):
        pass
    return tuple(places)
