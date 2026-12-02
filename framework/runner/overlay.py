"""`heimdall u-res overlay` on files (rank 4): YODA and ROOT files given by path drawn together, one page per object any
of them holds, one curve per file (per point, for a merged sweep), with no Run behind them. The engine reads each
page's numbers and matplotlib draws it, as for a Run (round 24); a ROOT file is read with uproot (Q3)."""

from __future__ import annotations

import fnmatch
import hashlib
import json
from pathlib import Path

import tomli_w

from .errors import HeimdallError
from .paths import cache_root, results_root
from .plot import _computed, write_index
from .plot_checks import page_settings
from .hepfiles import base_path
from .plot_data import objects_of, raws_of, rivet_reference, rivet_version
from .plot_figures import COUNTERS, Page, drawing_settings, mpl
from .plot_style import base_style, house_style, merge_style, style_file, style_of


# ── heimdall u-res overlay FILE…: pages from any YODA or ROOT files, no errand file ────────────────────────────

def is_plot_file(path: str) -> bool:
    return path.endswith((".yoda", ".yoda.gz", ".root"))


def _scatter(path: str, rows: list[tuple[float, float, float, float, float, float]]) -> str:
    """A Scatter2D as YODA text: rows (x, x−, x+, y, y−, y+), every digit kept."""
    body = "".join("\t".join(f"{v:.17g}" for v in row) + "\n" for row in rows)
    return (f"BEGIN YODA_SCATTER2D_V3 {path}\nPath: {path}\nTitle: \nType: Scatter2D\n---\n"
            f"# val1\terr1-\terr1+\tval2\terr2-\terr2+\n{body}END YODA_SCATTER2D_V3\n\n")


def _rows(obj) -> list[tuple[float, float, float, float, float, float]] | None:
    """A ROOT object's points as a Scatter2D's rows: a TH1's bins (its edges, contents and errors), a TGraph's points
    (with their errors, when it has them); None for anything else."""
    name = obj.classname
    if name.startswith("TH1"):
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


def _root_curves(path: Path, label: str | None, work: Path, tag: str) -> list[tuple[str, Path, dict[str, str | None]]]:
    """The curves a ROOT file holds, read with uproot: one per point of a merged sweep (App_yd2rt's: its `paths` tree
    has a point column), else one, of every TH1 and TGraph. Each curve's objects are written as Scatter2Ds into a
    YODA file of the overlay's own (`work`/<tag>-<point>.yoda), so the engine reads them as any YODA:
    (label, that file, {YODA path: None}). A ROOT file keeps no raw entries for min_entries here."""
    import uproot
    names: dict[str, str] = {}
    with uproot.open(path) as file:
        keys = {k.split(";")[0] for k in file.keys()}
        if "paths" not in keys:                         # not App_yd2rt's: every 1D object, by its path
            found = {"/" + k: _rows(file[k]) for k in keys
                     if not k.startswith("RAW/") and "/RAW/" not in k and not k.endswith("__entries")
                     and file[k].classname.startswith(("TH1", "TGraph"))}
            curves = {"": found}
        else:
            table = file["paths"].arrays(library="np")
            if "points.json" in keys:                    # a sweep: the legend is the swept values
                try:
                    for entry in json.loads(file["points.json"].member("fTitle"))["points"]:
                        swept = [v["label"] for v in entry["values"].values() if v.get("swept")]
                        names[entry["name"]] = ", ".join(swept) or entry["name"]
                except (ValueError, KeyError, TypeError):
                    pass
            points = table["point"] if "point" in table else [""] * len(table["root_path"])
            curves = {}
            for point, rpath, ypath in zip(points, table["root_path"], table["yoda_path"]):
                ypath, rpath = str(ypath), str(rpath)
                if ypath.startswith(("/RAW/", "/TMP/")) or ypath in COUNTERS or ypath.endswith("]") or rpath not in keys:
                    continue
                curves.setdefault(str(point), {})[ypath] = _rows(file[rpath])
    out = []
    for point, found in curves.items():
        found = {p: rows for p, rows in found.items() if rows}
        target = work / f"{tag}-{point or 'all'}.yoda"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("".join(_scatter(p, rows) for p, rows in sorted(found.items())), encoding="utf-8")
        shown = (label or path.stem) if point == "" else names.get(point, point)
        out.append((shown, target, {p: None for p in found}))
    return out


def reference(ref: str | None, data: str | None) -> tuple[Path, str | None, dict] | None:
    """The data an overlay draws (round 29 P5c.1): `--ref ANALYSIS[:GLOB]`, Rivet's reference file for the analysis
    (`rivet_reference`), its objects those GLOB matches (by their path without /REF); `--data FILE`, any YODA.
    (The file, the glob, what the page document records of it); None for neither."""
    if ref and data:
        raise HeimdallError("--ref and --data each name the data: give one")
    if data:
        found = Path(data).resolve()
        if not found.is_file():
            raise HeimdallError(f"no such file: {found}", where="--data")
        return found, None, {}
    if ref:
        analysis, _, glob = ref.partition(":")
        return rivet_reference(analysis, "--ref"), glob or None, {"version": rivet_version(), "analysis": analysis}
    return None


def data_for(path: str, held: list[str], glob: str | None) -> str | None:
    """The data object for a page of `path`: /REF + its path (its analysis's options left out), else the same path;
    one the glob does not match is not drawn."""
    for candidate in ("/REF" + base_path(path), "/REF" + path, path, base_path(path)):
        if candidate in held and (glob is None or fnmatch.fnmatch(candidate.removeprefix("/REF"), glob)
                                  or fnmatch.fnmatch(candidate.rsplit("/", 1)[-1], glob)):
            return candidate
    return None


def files(targets: list[str], outdir: Path | None, *, labels: list[str] | None = None, objects: list[str] = (),
          formats: list[str] = ("pdf", "png"), ratio: bool = False, style: str | None = None, say=print,
          ref: str | None = None, data: str | None = None) -> int:
    """Overlay YODA and ROOT files: one page per object any of them holds, one curve per file (per point, for a
    merged sweep), the engine's numbers drawn by matplotlib. `style` is a style file over base.toml, as
    [plot].style_file is for a run. `ref` or `data`: the data drawn on each page it has an object for (`reference`),
    the ratio then against it."""
    paths = [Path(t).resolve() for t in targets]
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        raise HeimdallError(f"no such file: {', '.join(missing)}")
    if labels and len(labels) != len(paths):
        raise HeimdallError(f"--labels gives {len(labels)} names for {len(paths)} files")
    key = hashlib.sha256("\n".join(map(str, paths)).encode()).hexdigest()[:12]
    work = cache_root() / "overlay" / key                       # its page documents: derived, rebuilt on demand
    outdir = (outdir or (results_root() / "plots" / paths[0].name.split(".")[0])).resolve()

    curves: list[tuple[str, Path, dict]] = []                   # in the order given
    for i, p in enumerate(paths):
        label = labels[i] if labels else None
        if p.name.endswith((".yoda", ".yoda.gz")):
            raws = raws_of(p)
            curves.append((label or p.name.split(".")[0], p, {o: "/RAW" + o if "/RAW" + o in raws else None
                                                              for o in objects_of(p)}))
        else:
            curves += _root_curves(p, label, work / "root", f"f{i}")

    pages_of = list(dict.fromkeys(o for _, _, found in curves for o in found))
    if objects:
        pages_of = [o for o in pages_of if any(fnmatch.fnmatch(o, g) for g in objects)]
    if not pages_of:
        raise HeimdallError("no 1D object to draw" + (f" matches {list(objects)}" if objects else ""))
    drawn_data = reference(ref, data)
    held = objects_of(drawn_data[0]) if drawn_data else []
    settings = {"output": {"formats": list(formats)}, "ratio": {"show": ratio}, "axes": {"auto_range": True}}
    layer = merge_style(house_style(), style_file(style) if style else {})   # the machine's and work dir's, then --style
    base = base_style()
    todo = []
    for path in pages_of:
        rel = path.strip("/").replace(":", "__")
        against = data_for(path, held, drawn_data[1]) if drawn_data else None
        page, _ = page_settings(settings, path, rel, outdir / rel, against is not None)
        document = {"page": page, "style": layer, "curve": [
            {"yoda": str(file), "path": path, **({"raw": found[path]} if found[path] else {}), "label": label}
            for label, file, found in curves if path in found]}
        if against:
            document["data"] = {"yoda": str(drawn_data[0]), "path": against, "label": "Data", **drawn_data[2]}
        config = work / f"{rel}.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(tomli_w.dumps(document), encoding="utf-8")
        todo.append(Page(rel, config, outdir / rel, object=path, document=document, style=style_of(layer, base=base),
                         rel=rel, root=outdir, data=(drawn_data[0], against) if against else None))
    failed = 0
    for name, why in _computed(todo).items():
        failed += 1
        say(f"plot: {name} failed: {why}")
    drawable = [p for p in todo if p.ranges]
    cells: dict[str, list[Page]] = {}
    for page in drawable:
        cells.setdefault(page.name.rpartition("/")[0], []).append(page)
    failed += mpl().draw(cells, drawing_settings(settings), say) if cells else 0
    drawn = [("", p.rel, p.output) for p in drawable
             if any(p.output.with_name(f"{p.output.name}.{f}").is_file() for f in formats)]
    if drawn:
        write_index(outdir, "heimdall plot", drawn)                 # V70
    say(f"plot: {len(drawn)} of {len(pages_of)} page(s), {len(curves)} curve(s) → {outdir}")
    return failed
