"""`heimdall u-res overlay` on files (rank 4): YODA and ROOT files given by path drawn together, one page per object any
of them holds, one curve per file (per point, for a merged sweep), with no Run behind them. The engine reads each
page's numbers and matplotlib draws it, as for a Run (round 24); a ROOT file is read with uproot (Q3)."""

from __future__ import annotations

import fnmatch
import hashlib
from pathlib import Path

import tomli_w

from core.primitives.errors import HeimdallError
from core.primitives.paths import cache_root, results_root
from plots.plot import _computed, write_index
from plots.plot_checks import page_settings
from core.primitives import formats as file_formats
from core.primitives import hepfiles
from core.primitives.hepfiles import base_path
from plots.plot_data import rivet_reference, rivet_version
from plots.plot_figures import Page, drawing_settings, mpl
from plots.plot_style import base_style, house_style, merge_style, style_file, style_of


# ── heimdall u-res overlay FILE…: pages from any YODA or ROOT files, no errand file ────────────────────────────

def is_plot_file(path: str) -> bool:
    return file_formats.readable(path)


def _root_curves(path: Path, label: str | None, work: Path, tag: str) -> list[tuple[str, Path, dict[str, str | None]]]:
    """The curves a ROOT file holds (hepfiles.root_curves): one per point of a merged sweep (App_yd2rt's), else one.
    Each curve's objects are written as Scatter2Ds into a YODA file of the overlay's own (`work`/<tag>-<point>.yoda), so
    the engine reads them as any YODA: (label, that file, {YODA path: None}). A ROOT file keeps no raw entries for
    min_entries here."""
    curves, names = hepfiles.root_curves(path)
    out = []
    for point, found in curves.items():
        target = work / f"{tag}-{point or 'all'}.yoda"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("".join(hepfiles.scatter_text(p, rows) for p, rows in sorted(found.items())), encoding="utf-8")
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
    """Overlay YODA, ROOT and table files: one page per object any of them holds, one curve per file (per point,
    for a merged sweep), the engine's numbers drawn by matplotlib. `style` is a style file over base.toml, as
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
        if file_formats.ending(p) != ".root":                   # a table is converted first (round 51 P2.4)
            p = file_formats.as_yoda(p, work / "tables")
            raws = hepfiles.raw_twins(p)
            curves.append((label or p.name.split(".")[0], p, {o: "/RAW" + o if "/RAW" + o in raws else None
                                                              for o in hepfiles.objects(p)}))
        else:
            curves += _root_curves(p, label, work / "root", f"f{i}")

    pages_of = list(dict.fromkeys(o for _, _, found in curves for o in found))
    if objects:
        pages_of = [o for o in pages_of if any(fnmatch.fnmatch(o, g) for g in objects)]
    if not pages_of:
        raise HeimdallError("no 1D object to draw" + (f" matches {list(objects)}" if objects else ""))
    drawn_data = reference(ref, data)
    if drawn_data:                                              # --data a table or ROOT file: converted (round 51 P2.4)
        drawn_data = (file_formats.as_yoda(drawn_data[0], work / "tables"), *drawn_data[1:])
    held = hepfiles.objects(drawn_data[0]) if drawn_data else []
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
    batches: dict[str, list[Page]] = {}
    for page in drawable:
        batches.setdefault(page.name.rpartition("/")[0], []).append(page)
    failed += mpl().draw(batches, drawing_settings(settings), say) if batches else 0
    drawn = [("", p.rel, p.output) for p in drawable
             if any(p.output.with_name(f"{p.output.name}.{f}").is_file() for f in formats)]
    if drawn:
        write_index(outdir, "heimdall plot", drawn)                 # V70
    say(f"plot: {len(drawn)} of {len(pages_of)} page(s), {len(curves)} curve(s) → {outdir}")
    return failed
