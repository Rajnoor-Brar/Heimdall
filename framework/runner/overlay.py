"""`heimdall overlay` on files (rank 4): YODA and ROOT files given by path drawn together through Paint, one page per
object any of them holds, one curve per file (per point, for a merged sweep), with no Run behind them."""

from __future__ import annotations

import fnmatch
import hashlib
import json
from pathlib import Path

import tomli_w

from .errors import HeimdallError
from .paths import apps_dir, cache_root, results_root
from .plot import _paint, write_index
from .plot_checks import page_settings
from .plot_data import merge, objects_of, raws_of, root_name
from .plot_figures import COUNTERS
from .plot_style import for_root, house_style, merge_style, style_file


# ── heimdall overlay FILE…: pages from any YODA or ROOT files, no errand file ────────────────────────────

def is_plot_file(path: str) -> bool:
    return path.endswith((".yoda", ".yoda.gz", ".root"))


def _root_curves(path: Path, label: str | None) -> list[tuple[str, Path, dict[str, tuple[str, str | None]]]]:
    """The curves a ROOT file holds: one per point of a merged sweep (its paths tree has a point
    column), else one. Each: (label, file, {yoda path: (object, raw object or None)})."""
    import json

    import uproot
    with uproot.open(path) as file:
        keys = {k.split(";")[0] for k in file.keys()}
        if "paths" not in keys:                         # not App_yd2rt's: every 1D object, by its path
            found = {"/" + k: (k, None) for k in keys
                     if not k.startswith("RAW/") and "/RAW/" not in k and not k.endswith("__entries")
                     and file[k].classname.startswith(("TH1", "TGraph"))}
            return [(label or path.stem, path, found)]
        table = file["paths"].arrays(library="np")
        names = {}
        if "points.json" in keys:                        # a sweep: the legend is the swept values
            try:
                for entry in json.loads(file["points.json"].member("fTitle"))["points"]:
                    swept = [v["label"] for v in entry["values"].values() if v.get("swept")]
                    names[entry["name"]] = ", ".join(swept) or entry["name"]
            except (ValueError, KeyError, TypeError):
                pass
    points = table["point"] if "point" in table else [""] * len(table["root_path"])
    curves: dict[str, dict] = {}
    for point, rpath, ypath in zip(points, table["root_path"], table["yoda_path"]):
        ypath, rpath = str(ypath), str(rpath)
        if ypath.startswith(("/RAW/", "/TMP/")) or ypath in COUNTERS or ypath.endswith("]"):
            continue
        raw_path = f"{point}/RAW/{rpath[len(point) + 1:]}" if point else f"RAW/{rpath}"
        raw = raw_path if raw_path in keys and f"{raw_path}__entries" in keys else None
        curves.setdefault(str(point), {})[ypath] = (rpath, raw)
    if len(curves) == 1 and "" in curves:
        return [(label or path.stem, path, curves[""])]
    return [(names.get(p, p), path, objects) for p, objects in curves.items()]


def files(targets: list[str], outdir: Path | None, *, labels: list[str] | None = None, objects: list[str] = (),
          formats: list[str] = ("pdf", "png"), ratio: bool = False, style: str | None = None, say=print) -> int:
    """Overlay YODA and ROOT files through Paint: one page per object any of them holds, one curve
    per file (per point, for a merged sweep). YODA files are merged into one ROOT file first.
    `style` is a style file over base.toml, as [plot].style_file is for a run."""
    paths = [Path(t).resolve() for t in targets]
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        raise HeimdallError(f"no such file: {', '.join(missing)}")
    if labels and len(labels) != len(paths):
        raise HeimdallError(f"--labels gives {len(labels)} names for {len(paths)} files")
    paint = apps_dir() / "Paint.exe"
    if not paint.exists():
        raise HeimdallError(f"{paint} is not built", hint="heimdall build --framework")
    key = hashlib.sha256("\n".join(map(str, paths)).encode()).hexdigest()[:12]
    work = cache_root() / "overlay" / key                       # its page documents: derived, rebuilt on demand
    outdir = (outdir or (results_root() / "plots" / paths[0].name.split(".")[0])).resolve()

    yodas = [(i, p) for i, p in enumerate(paths) if p.name.endswith((".yoda", ".yoda.gz"))]
    curves: list[tuple[str, Path, dict]] = [None] * len(paths)       # in the order given
    if yodas:
        tags = {i: f"f{i}" for i, _ in yodas}
        merged = merge({tags[i]: p for i, p in yodas}, work / "files.root", work / "files.sha256")
        for i, p in yodas:
            raws = raws_of(p)
            found = {o: (f"{tags[i]}/{root_name(o)}",
                         f"{tags[i]}/RAW/{root_name(o)}" if "/RAW" + o in raws else None)
                     for o in objects_of(p)}
            curves[i] = [(labels[i] if labels else p.name.split(".")[0], merged, found)]
    for i, p in enumerate(paths):
        if curves[i] is None:
            curves[i] = _root_curves(p, labels[i] if labels else None)
    curves = [c for group in curves for c in group]

    pages_of = list(dict.fromkeys(o for _, _, found in curves for o in found))
    if objects:
        pages_of = [o for o in pages_of if any(fnmatch.fnmatch(o, g) for g in objects)]
    if not pages_of:
        raise HeimdallError("no 1D object to draw" + (f" matches {list(objects)}" if objects else ""))
    settings = {"output": {"formats": list(formats)}, "ratio": {"show": ratio}, "axes": {"auto_range": True}}
    layer = merge_style(house_style(), style_file(style) if style else {})   # the machine's and work dir's, then --style
    failed, written = 0, {}
    for path in pages_of:
        rel = path.strip("/").replace(":", "__")
        page, _ = page_settings(settings, path, rel, outdir / rel, False)
        document = {"page": page, "style": layer, "curve": [
            {"file": str(file), "object": found[path][0], **({"raw": found[path][1]} if found[path][1] else {}),
             "label": label} for label, file, found in curves if path in found]}
        config = work / f"{rel}.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(tomli_w.dumps(for_root(document)), encoding="utf-8")
        written[str(config)] = rel
    drawn = []
    for config, (ok, why) in _paint(paint, [Path(c) for c in written]).items():
        if not ok:
            failed += 1
            say(f"plot: {written[config]} failed: {why}")
        else:
            drawn.append(("", written[config], outdir / written[config]))
    if drawn:
        write_index(outdir, "heimdall plot", drawn)                 # V70
    say(f"plot: {len(pages_of) - failed} of {len(pages_of)} page(s), {len(curves)} curve(s) → {outdir}")
    return failed
